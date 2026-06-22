import threading

# Thread lock to ensure thread safety for in-memory operations in Flask
_db_lock = threading.Lock()

# Initial sample dataset (at least 5 items)
INITIAL_ITEMS = [
    {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brand": "Silk",
        "barcode": "0039949001234",
        "ingredients": "Filtered water, almonds, cane sugar, sea salt",
        "price": 4.99,
        "stock": 20,
        "category": "Beverages",
        "nutriscore_grade": "b",
        "image_url": "https://images.openfoodfacts.org/images/products/003/994/900/1234/front_en.3.400.jpg"
    },
    {
        "id": 2,
        "product_name": "Whole Wheat Bread",
        "brand": "Oroweat",
        "barcode": "0073472001101",
        "ingredients": "Whole wheat flour, water, organic sugar, yeast",
        "price": 3.79,
        "stock": 15,
        "category": "Bakery",
        "nutriscore_grade": "a",
        "image_url": ""
    },
    {
        "id": 3,
        "product_name": "Greek Yogurt - Honey",
        "brand": "Fage",
        "barcode": "0089832001024",
        "ingredients": "Grade A pasteurized skimmed milk, honey",
        "price": 1.49,
        "stock": 40,
        "category": "Dairy",
        "nutriscore_grade": "c",
        "image_url": ""
    },
    {
        "id": 4,
        "product_name": "Extra Virgin Olive Oil",
        "brand": "Filippo Berio",
        "barcode": "0070514002305",
        "ingredients": "Refined olive oil, extra virgin olive oil",
        "price": 12.99,
        "stock": 10,
        "category": "Pantry",
        "nutriscore_grade": "d",
        "image_url": ""
    },
    {
        "id": 5,
        "product_name": "Dark Chocolate 70%",
        "brand": "Lindt",
        "barcode": "0037466005202",
        "ingredients": "Chocolate, sugar, cocoa butter, soy lecithin",
        "price": 3.49,
        "stock": 30,
        "category": "Snacks",
        "nutriscore_grade": "d",
        "image_url": ""
    }
]

# Active inventory data stored in-memory
_inventory = [dict(item) for item in INITIAL_ITEMS]
_next_id = 6

def get_all():
    """Return a copy of all inventory items."""
    with _db_lock:
        return [dict(item) for item in _inventory]

def get_by_id(item_id):
    """Return a copy of a single inventory item by ID, or None if not found."""
    with _db_lock:
        for item in _inventory:
            if item["id"] == item_id:
                return dict(item)
        return None

def add_item(item_data):
    """Add a new item to the inventory, generating a unique ID."""
    global _next_id
    with _db_lock:
        new_item = {
            "id": _next_id,
            "product_name": item_data.get("product_name", "Unknown Product"),
            "brand": item_data.get("brand", "Unknown Brand"),
            "barcode": item_data.get("barcode", ""),
            "ingredients": item_data.get("ingredients", ""),
            "price": float(item_data.get("price", 0.0)),
            "stock": int(item_data.get("stock", 0)),
            "category": item_data.get("category", "Uncategorized"),
            "nutriscore_grade": item_data.get("nutriscore_grade", ""),
            "image_url": item_data.get("image_url", "")
        }
        _inventory.append(new_item)
        _next_id += 1
        return dict(new_item)

def update_item(item_id, patch_data):
    """Partially update an inventory item by ID (PATCH)."""
    with _db_lock:
        for item in _inventory:
            if item["id"] == item_id:
                # Disallow updating the ID itself
                if "id" in patch_data:
                    del patch_data["id"]
                
                # Apply updates with proper types if provided
                if "product_name" in patch_data:
                    item["product_name"] = str(patch_data["product_name"])
                if "brand" in patch_data:
                    item["brand"] = str(patch_data["brand"])
                if "barcode" in patch_data:
                    item["barcode"] = str(patch_data["barcode"])
                if "ingredients" in patch_data:
                    item["ingredients"] = str(patch_data["ingredients"])
                if "price" in patch_data:
                    item["price"] = float(patch_data["price"])
                if "stock" in patch_data:
                    item["stock"] = int(patch_data["stock"])
                if "category" in patch_data:
                    item["category"] = str(patch_data["category"])
                if "nutriscore_grade" in patch_data:
                    item["nutriscore_grade"] = str(patch_data["nutriscore_grade"])
                if "image_url" in patch_data:
                    item["image_url"] = str(patch_data["image_url"])
                
                return dict(item)
        return None

def delete_item(item_id):
    """Delete an item by ID. Returns True if deleted, False if not found."""
    with _db_lock:
        for idx, item in enumerate(_inventory):
            if item["id"] == item_id:
                _inventory.pop(idx)
                return True
        return False

def reset_db():
    """Reset the database to the initial 5 items. Primarily for unit tests."""
    global _next_id, _inventory
    with _db_lock:
        _inventory = [dict(item) for item in INITIAL_ITEMS]
        _next_id = 6
