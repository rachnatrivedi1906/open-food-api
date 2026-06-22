import pytest
import json
from app import app
import inventory_data

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        inventory_data.reset_db()
        yield client
        inventory_data.reset_db()

def test_get_inventory(client):
    """Test retrieving all inventory items."""
    res = client.get("/inventory")
    assert res.status_code == 200
    data = res.get_json()
    assert isinstance(data, list)
    assert len(data) == 5
    assert data[0]["product_name"] == "Organic Almond Milk"

def test_get_item_success(client):
    """Test retrieving a single inventory item by ID."""
    res = client.get("/inventory/1")
    assert res.status_code == 200
    data = res.get_json()
    assert data["id"] == 1
    assert data["product_name"] == "Organic Almond Milk"
    assert data["price"] == 4.99

def test_get_item_not_found(client):
    """Test retrieving a non-existent inventory item."""
    res = client.get("/inventory/999")
    assert res.status_code == 404
    data = res.get_json()
    assert "error" in data
    assert "not found" in data["error"].lower()

def test_create_item_success(client):
    """Test creating a new inventory item successfully."""
    payload = {
        "product_name": "Greek Yogurt - Blueberry",
        "brand": "Chobani",
        "barcode": "00789123456",
        "ingredients": "Milk, blueberries, cane sugar",
        "price": 1.99,
        "stock": 50,
        "category": "Dairy",
        "nutriscore_grade": "a",
        "image_url": "http://example.com/yogurt.jpg"
    }
    res = client.post("/inventory", json=payload)
    assert res.status_code == 201
    data = res.get_json()
    assert data["id"] == 6
    assert data["product_name"] == payload["product_name"]
    assert data["price"] == 1.99
    assert data["stock"] == 50
    
    # Confirm it was added to database
    get_res = client.get("/inventory/6")
    assert get_res.status_code == 200

def test_create_item_missing_name(client):
    """Test creating an item with missing or empty product name."""
    payload = {
        "price": 1.99,
        "stock": 50
    }
    res = client.post("/inventory", json=payload)
    assert res.status_code == 400
    data = res.get_json()
    assert "missing" in data["error"].lower() or "product_name" in data["error"].lower()

def test_create_item_invalid_price(client):
    """Test creating an item with an invalid price (negative or non-numeric)."""
    payload = {
        "product_name": "Test Product",
        "price": -1.50,
        "stock": 10
    }
    res = client.post("/inventory", json=payload)
    assert res.status_code == 400
    assert "price" in res.get_json()["error"].lower()

    payload["price"] = "abc"
    res = client.post("/inventory", json=payload)
    assert res.status_code == 400
    assert "price" in res.get_json()["error"].lower()

def test_create_item_invalid_stock(client):
    """Test creating an item with an invalid stock (negative or non-integer)."""
    payload = {
        "product_name": "Test Product",
        "price": 1.50,
        "stock": -5
    }
    res = client.post("/inventory", json=payload)
    assert res.status_code == 400
    assert "stock" in res.get_json()["error"].lower()

    payload["stock"] = 5.5
    res = client.post("/inventory", json=payload)
    assert res.status_code == 400
    assert "stock" in res.get_json()["error"].lower()

def test_patch_item_success(client):
    """Test patching an item partially."""
    payload = {
        "price": 5.49,
        "stock": 18
    }
    res = client.patch("/inventory/1", json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data["price"] == 5.49
    assert data["stock"] == 18
    assert data["product_name"] == "Organic Almond Milk"  # Unchanged

def test_patch_item_invalid_fields(client):
    """Test patching an item with invalid fields."""
    # Invalid negative price
    res = client.patch("/inventory/1", json={"price": -1.0})
    assert res.status_code == 400
    
    # Invalid stock (string)
    res = client.patch("/inventory/1", json={"stock": "abc"})
    assert res.status_code == 400

def test_patch_item_not_found(client):
    """Test patching an item that doesn't exist."""
    res = client.patch("/inventory/999", json={"price": 10.00})
    assert res.status_code == 404

def test_delete_item_success(client):
    """Test deleting an item."""
    res = client.delete("/inventory/1")
    assert res.status_code == 200
    assert "deleted" in res.get_json()["message"].lower()

    # Confirm it's gone
    res_get = client.get("/inventory/1")
    assert res_get.status_code == 404

def test_delete_item_not_found(client):
    """Test deleting an item that doesn't exist."""
    res = client.delete("/inventory/999")
    assert res.status_code == 404
