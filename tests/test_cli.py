import pytest
from unittest.mock import patch, Mock, call
import sys
import requests
import cli

@pytest.fixture
def mock_argv():
    """Backup and restore sys.argv."""
    old_argv = sys.argv
    yield
    sys.argv = old_argv

# --- Test Command Dispatcher and Help ---

def test_cli_no_args(mock_argv, capsys):
    """Test running CLI without arguments displays help."""
    sys.argv = ["cli.py"]
    with pytest.raises(SystemExit) as excinfo:
        cli.main()
    assert excinfo.value.code == 0
    captured = capsys.readouterr()
    assert "Inventory Management System CLI" in captured.out
    assert "Usage:" in captured.out

def test_cli_unknown_command(mock_argv, capsys):
    """Test running CLI with an unknown command displays error and help."""
    sys.argv = ["cli.py", "invalidcmd"]
    with pytest.raises(SystemExit) as excinfo:
        cli.main()
    assert excinfo.value.code == 1
    captured = capsys.readouterr()
    assert "Unknown command 'invalidcmd'" in captured.out


# --- Test 'list' Command ---

@patch("requests.get")
def test_cli_list_empty(mock_get, mock_argv, capsys):
    """Test 'list' command when inventory is empty."""
    sys.argv = ["cli.py", "list"]
    mock_res = Mock()
    mock_res.status_code = 200
    mock_res.json.return_value = []
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "Inventory is currently empty." in captured.out

@patch("requests.get")
def test_cli_list_success(mock_get, mock_argv, capsys):
    """Test 'list' command with items."""
    sys.argv = ["cli.py", "list"]
    mock_res = Mock()
    mock_res.status_code = 200
    mock_res.json.return_value = [
        {
            "id": 1,
            "product_name": "Organic Almond Milk",
            "brand": "Silk",
            "price": 4.99,
            "stock": 20,
            "category": "Beverages"
        }
    ]
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "Organic Almond Milk" in captured.out
    assert "Silk" in captured.out
    assert "$4.99" in captured.out

@patch("requests.get")
def test_cli_list_connection_error(mock_get, mock_argv, capsys):
    """Test 'list' command on server connection failure."""
    sys.argv = ["cli.py", "list"]
    mock_get.side_effect = requests.RequestException("Connection refused")

    cli.main()
    captured = capsys.readouterr()
    assert "Failed to connect to the Flask API" in captured.out


# --- Test 'view' Command ---

def test_cli_view_missing_id(mock_argv, capsys):
    """Test 'view' command without specifying an ID."""
    sys.argv = ["cli.py", "view"]
    with pytest.raises(SystemExit) as excinfo:
        cli.main()
    assert excinfo.value.code == 1
    captured = capsys.readouterr()
    assert "requires an ID" in captured.out

@patch("requests.get")
def test_cli_view_success(mock_get, mock_argv, capsys):
    """Test 'view' command with a valid existing ID."""
    sys.argv = ["cli.py", "view", "1"]
    mock_res = Mock()
    mock_res.status_code = 200
    mock_res.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk",
        "barcode": "12345",
        "ingredients": "Almonds, water",
        "price": 4.99,
        "stock": 20,
        "category": "Beverages",
        "nutriscore_grade": "b",
        "image_url": "http://img.jpg"
    }
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "Organic Almond Milk" in captured.out
    assert "Silk" in captured.out
    assert "Nutri-Score: B" in captured.out

@patch("requests.get")
def test_cli_view_not_found(mock_get, mock_argv, capsys):
    """Test 'view' command with a non-existent ID."""
    sys.argv = ["cli.py", "view", "999"]
    mock_res = Mock()
    mock_res.status_code = 404
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "item with ID '999' not found" in captured.out


# --- Test 'add' Command ---

@patch("requests.post")
@patch("builtins.input")
def test_cli_add_success(mock_input, mock_post, mock_argv, capsys):
    """Test interactive 'add' command under successful scenario."""
    sys.argv = ["cli.py", "add"]
    
    # Mock sequence of user inputs for prompts:
    # Name, Brand, Barcode, Ingredients, Price, Stock, Category
    mock_input.side_effect = [
        "Soy Milk",
        "Silk",
        "112233",
        "Soybeans, water",
        "3.99",
        "15",
        "Beverages"
    ]

    mock_res = Mock()
    mock_res.status_code = 201
    mock_res.json.return_value = {
        "id": 6,
        "product_name": "Soy Milk",
        "brand": "Silk",
        "barcode": "112233",
        "ingredients": "Soybeans, water",
        "price": 3.99,
        "stock": 15,
        "category": "Beverages",
        "nutriscore_grade": "a",
        "image_url": ""
    }
    mock_post.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "successfully added! ID assigned: 6" in captured.out
    assert "Soy Milk" in captured.out


# --- Test 'update' Command ---

@patch("requests.patch")
@patch("requests.get")
@patch("builtins.input")
def test_cli_update_success(mock_input, mock_get, mock_patch, mock_argv, capsys):
    """Test interactive 'update' command successfully applying partial fields."""
    sys.argv = ["cli.py", "update", "1"]
    
    # Mock current item lookup response
    mock_get_res = Mock()
    mock_get_res.status_code = 200
    mock_get_res.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk",
        "barcode": "12345",
        "ingredients": "Almonds, water",
        "price": 4.99,
        "stock": 20,
        "category": "Beverages",
        "nutriscore_grade": "b",
        "image_url": "http://img.jpg"
    }
    mock_get.return_value = mock_get_res

    # Mock user input: keep defaults for everything EXCEPT price (change to 5.49)
    # Fields prompted: product_name, brand, barcode, ingredients, price, stock, category
    mock_input.side_effect = [
        "",  # Name
        "",  # Brand
        "",  # Barcode
        "",  # Ingredients
        "5.49",  # Price (modified)
        "",  # Stock
        ""   # Category
    ]

    mock_patch_res = Mock()
    mock_patch_res.status_code = 200
    mock_patch_res.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk",
        "barcode": "12345",
        "ingredients": "Almonds, water",
        "price": 5.49,
        "stock": 20,
        "category": "Beverages",
        "nutriscore_grade": "b",
        "image_url": "http://img.jpg"
    }
    mock_patch.return_value = mock_patch_res

    cli.main()
    captured = capsys.readouterr()
    assert "successfully updated" in captured.out
    assert "$5.49" in captured.out


# --- Test 'delete' Command ---

@patch("requests.delete")
@patch("requests.get")
@patch("builtins.input")
def test_cli_delete_confirmed(mock_input, mock_get, mock_delete, mock_argv, capsys):
    """Test 'delete' command when user confirms deletion."""
    sys.argv = ["cli.py", "delete", "1"]
    
    mock_get_res = Mock()
    mock_get_res.status_code = 200
    mock_get_res.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk"
    }
    mock_get.return_value = mock_get_res

    # Mock user confirms 'y'
    mock_input.return_value = "y"

    mock_del_res = Mock()
    mock_del_res.status_code = 200
    mock_del_res.json.return_value = {"message": "Inventory item with ID 1 has been deleted."}
    mock_delete.return_value = mock_del_res

    cli.main()
    captured = capsys.readouterr()
    assert "has been deleted" in captured.out

@patch("requests.get")
@patch("builtins.input")
def test_cli_delete_cancelled(mock_input, mock_get, mock_argv, capsys):
    """Test 'delete' command when user declines confirmation."""
    sys.argv = ["cli.py", "delete", "1"]
    
    mock_get_res = Mock()
    mock_get_res.status_code = 200
    mock_get_res.json.return_value = {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk"
    }
    mock_get.return_value = mock_get_res

    # Mock user declines 'n'
    mock_input.return_value = "n"

    cli.main()
    captured = capsys.readouterr()
    assert "Deletion cancelled." in captured.out


# --- Test 'search-api' and 'import-api' Commands ---

@patch("requests.get")
def test_cli_search_api_barcode_match(mock_get, mock_argv, capsys):
    """Test querying external API search with numeric barcode."""
    sys.argv = ["cli.py", "search-api", "737628064502"]
    
    mock_res = Mock()
    mock_res.status_code = 200
    mock_res.json.return_value = {
        "product_name": "Organic Tofu",
        "brand": "House Foods",
        "barcode": "737628064502",
        "ingredients": "Soybeans, calcium sulfate",
        "category": "Pantry",
        "nutriscore_grade": "a",
        "image_url": "http://img.jpg"
    }
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "OpenFoodFacts Barcode Match" in captured.out
    assert "Organic Tofu" in captured.out

@patch("requests.get")
def test_cli_search_api_name_match(mock_get, mock_argv, capsys):
    """Test querying external API search by keyword name."""
    sys.argv = ["cli.py", "search-api", "milk"]
    
    # First requests is digit check check? No, term is 'milk', so it goes to name search.
    mock_res = Mock()
    mock_res.status_code = 200
    mock_res.json.return_value = [
        {
            "product_name": "Soy Milk",
            "brand": "Silk",
            "barcode": "112233",
            "category": "Beverages",
            "nutriscore_grade": "a"
        }
    ]
    mock_get.return_value = mock_res

    cli.main()
    captured = capsys.readouterr()
    assert "Found 1 matching products" in captured.out
    assert "Soy Milk" in captured.out

@patch("requests.post")
@patch("requests.get")
@patch("builtins.input")
def test_cli_import_api_barcode_success(mock_input, mock_get, mock_post, mock_argv, capsys):
    """Test importing product by barcode successfully."""
    sys.argv = ["cli.py", "import-api", "737628064502"]
    
    # 1. Fetch barcode details mock response
    mock_get_res = Mock()
    mock_get_res.status_code = 200
    mock_get_res.json.return_value = {
        "product_name": "Organic Tofu",
        "brand": "House Foods",
        "barcode": "737628064502",
        "ingredients": "Soybeans, water",
        "category": "Pantry",
        "nutriscore_grade": "a",
        "image_url": "http://img.jpg"
    }
    mock_get.return_value = mock_get_res

    # 2. Mock inputs: Confirm import ('y'), price ('2.99'), stock ('24')
    mock_input.side_effect = ["y", "2.99", "24"]

    # 3. Post request response mock
    mock_post_res = Mock()
    mock_post_res.status_code = 201
    mock_post_res.json.return_value = {
        "id": 6,
        "product_name": "Organic Tofu",
        "brand": "House Foods",
        "barcode": "737628064502",
        "ingredients": "Soybeans, water",
        "price": 2.99,
        "stock": 24,
        "category": "Pantry",
        "nutriscore_grade": "a",
        "image_url": "http://img.jpg"
    }
    mock_post.return_value = mock_post_res

    cli.main()
    captured = capsys.readouterr()
    assert "Product successfully imported! New ID: 6" in captured.out
    assert "Organic Tofu" in captured.out
