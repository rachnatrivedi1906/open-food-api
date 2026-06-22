import pytest
from unittest.mock import patch, Mock
import requests
import api_helpers
from app import app

# Sample mock product from OpenFoodFacts
MOCK_RAW_PRODUCT = {
    "status": 1,
    "product": {
        "product_name": "Test Mock Milk",
        "brands": "Mock Brand",
        "code": "1234567890",
        "ingredients_text": "Mock water, Mock flavor",
        "categories": "Beverages, Milks",
        "nutriscore_grade": "a",
        "image_url": "http://example.com/mock.jpg"
    }
}

MOCK_RAW_SEARCH = {
    "products": [
        {
            "product_name": "Test Mock Milk 1",
            "brands": "Mock Brand 1",
            "code": "12345678901",
            "ingredients_text": "Mock ingredients 1",
            "categories": "Beverages",
            "nutriscore_grade": "a",
            "image_url": "http://example.com/mock1.jpg"
        },
        {
            "product_name": "Test Mock Milk 2",
            "brands": "Mock Brand 2",
            "code": "12345678902",
            "ingredients_text": "Mock ingredients 2",
            "categories": "Beverages",
            "nutriscore_grade": "b",
            "image_url": "http://example.com/mock2.jpg"
        }
    ]
}

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


# --- Helper Function Tests ---

@patch("requests.get")
def test_fetch_product_by_barcode_success(mock_get):
    """Test fetching product details successfully from OpenFoodFacts."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_RAW_PRODUCT
    mock_get.return_value = mock_response

    res = api_helpers.fetch_product_by_barcode("1234567890")
    assert res is not None
    assert res["product_name"] == "Test Mock Milk"
    assert res["brand"] == "Mock Brand"
    assert res["barcode"] == "1234567890"
    assert res["category"] == "Beverages"
    assert res["nutriscore_grade"] == "a"

@patch("requests.get")
def test_fetch_product_by_barcode_not_found(mock_get):
    """Test fetching product details that are not found (status 0 or no product)."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"status": 0, "status_verbose": "product not found"}
    mock_get.return_value = mock_response

    res = api_helpers.fetch_product_by_barcode("1234567890")
    assert res is None

@patch("requests.get")
def test_fetch_product_by_barcode_http_error(mock_get):
    """Test handling of HTTP error code on barcode lookup."""
    mock_response = Mock()
    mock_response.status_code = 404
    mock_get.return_value = mock_response

    res = api_helpers.fetch_product_by_barcode("1234567890")
    assert res is None

@patch("requests.get")
def test_fetch_product_by_barcode_exception(mock_get):
    """Test handling of request exceptions (e.g. timeout) on barcode lookup."""
    mock_get.side_effect = requests.RequestException("Timeout")
    res = api_helpers.fetch_product_by_barcode("1234567890")
    assert res is None

def test_fetch_product_by_barcode_invalid_input():
    """Test fetching product details with invalid input barcode."""
    assert api_helpers.fetch_product_by_barcode(None) is None
    assert api_helpers.fetch_product_by_barcode("") is None
    assert api_helpers.fetch_product_by_barcode("abc") is None


@patch("requests.get")
def test_search_products_by_name_success(mock_get):
    """Test searching products by name successfully."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_RAW_SEARCH
    mock_get.return_value = mock_response

    res = api_helpers.search_products_by_name("milk")
    assert len(res) == 2
    assert res[0]["product_name"] == "Test Mock Milk 1"
    assert res[1]["product_name"] == "Test Mock Milk 2"

@patch("requests.get")
def test_search_products_by_name_exception(mock_get):
    """Test handling of exception on product name search."""
    mock_get.side_effect = requests.RequestException("Connection error")
    res = api_helpers.search_products_by_name("milk")
    assert res == []

def test_search_products_by_name_invalid_input():
    """Test search with empty/none input."""
    assert api_helpers.search_products_by_name(None) == []
    assert api_helpers.search_products_by_name("   ") == []


# --- Route Integration Tests ---

@patch("api_helpers.fetch_product_by_barcode")
def test_route_external_product_success(mock_fetch, client):
    """Test the GET /external/product/<barcode> route under success conditions."""
    mock_product = {
        "product_name": "Test Mock Milk",
        "brand": "Mock Brand",
        "barcode": "1234567890",
        "ingredients": "Mock ingredients",
        "category": "Beverages",
        "nutriscore_grade": "a",
        "image_url": "http://example.com/mock.jpg"
    }
    mock_fetch.return_value = mock_product

    res = client.get("/external/product/1234567890")
    assert res.status_code == 200
    assert res.get_json() == mock_product

@patch("api_helpers.fetch_product_by_barcode")
def test_route_external_product_not_found(mock_fetch, client):
    """Test GET /external/product/<barcode> returning 404."""
    mock_fetch.return_value = None

    res = client.get("/external/product/1234567890")
    assert res.status_code == 404
    assert "error" in res.get_json()

@patch("api_helpers.search_products_by_name")
def test_route_external_search_success(mock_search, client):
    """Test GET /external/search returning success lists."""
    mock_results = [{"product_name": "Test Milk"}]
    mock_search.return_value = mock_results

    res = client.get("/external/search?q=milk")
    assert res.status_code == 200
    assert res.get_json() == mock_results

def test_route_external_search_missing_param(client):
    """Test GET /external/search without query param q returns 400."""
    res = client.get("/external/search")
    assert res.status_code == 400
    assert "error" in res.get_json()
