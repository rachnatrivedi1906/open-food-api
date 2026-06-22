from flask import Flask, jsonify, request
import inventory_data
import api_helpers

app = Flask(__name__)

# Error Handler helper
def error_response(message, status_code):
    return jsonify({"error": message}), status_code

@app.route("/inventory", methods=["GET"])
def get_inventory():
    """Returns all inventory items."""
    items = inventory_data.get_all()
    return jsonify(items), 200

@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_item(item_id):
    """Returns a single item by ID."""
    item = inventory_data.get_by_id(item_id)
    if not item:
        return error_response(f"Inventory item with ID {item_id} not found.", 404)
    return jsonify(item), 200

@app.route("/inventory", methods=["POST"])
def create_item():
    """Adds a new item to the inventory."""
    data = request.get_json(silent=True)
    if not data:
        return error_response("Invalid or missing JSON payload.", 400)
    
    # Validation: product_name is required
    product_name = data.get("product_name")
    if not product_name or not isinstance(product_name, str) or not product_name.strip():
        return error_response("Missing or empty required field: 'product_name'.", 400)
    
    # Validation: price
    price = data.get("price")
    if price is None:
        return error_response("Missing required field: 'price'.", 400)
    try:
        price_val = float(price)
        if price_val < 0:
            return error_response("Field 'price' must be a non-negative number.", 400)
    except (ValueError, TypeError):
        return error_response("Field 'price' must be numeric.", 400)

    # Validation: stock
    stock = data.get("stock")
    if stock is None:
        return error_response("Missing required field: 'stock'.", 400)
    try:
        # Check if it's actually an integer, not a float represented as a string or float directly
        if isinstance(stock, float) and not stock.is_integer():
            raise ValueError
        stock_val = int(stock)
        if stock_val < 0:
            return error_response("Field 'stock' must be a non-negative integer.", 400)
    except (ValueError, TypeError):
        return error_response("Field 'stock' must be an integer.", 400)

    # Prepare item data (clean formats)
    cleaned_data = {
        "product_name": product_name.strip(),
        "brand": str(data.get("brand", "")).strip(),
        "barcode": str(data.get("barcode", "")).strip(),
        "ingredients": str(data.get("ingredients", "")).strip(),
        "price": price_val,
        "stock": stock_val,
        "category": str(data.get("category", "")).strip(),
        "nutriscore_grade": str(data.get("nutriscore_grade", "")).strip(),
        "image_url": str(data.get("image_url", "")).strip()
    }
    
    new_item = inventory_data.add_item(cleaned_data)
    return jsonify(new_item), 201

@app.route("/inventory/<int:item_id>", methods=["PATCH"])
def patch_item(item_id):
    """Partially updates an existing item."""
    item = inventory_data.get_by_id(item_id)
    if not item:
        return error_response(f"Inventory item with ID {item_id} not found.", 404)

    data = request.get_json(silent=True)
    if data is None:
        return error_response("Invalid or missing JSON payload.", 400)
    
    # We must validate any fields that are being patched
    patch_fields = {}

    if "product_name" in data:
        product_name = data["product_name"]
        if not isinstance(product_name, str) or not product_name.strip():
            return error_response("Field 'product_name' cannot be empty.", 400)
        patch_fields["product_name"] = product_name.strip()

    if "brand" in data:
        patch_fields["brand"] = str(data["brand"]).strip()

    if "barcode" in data:
        patch_fields["barcode"] = str(data["barcode"]).strip()

    if "ingredients" in data:
        patch_fields["ingredients"] = str(data["ingredients"]).strip()

    if "category" in data:
        patch_fields["category"] = str(data["category"]).strip()

    if "nutriscore_grade" in data:
        patch_fields["nutriscore_grade"] = str(data["nutriscore_grade"]).strip()

    if "image_url" in data:
        patch_fields["image_url"] = str(data["image_url"]).strip()

    if "price" in data:
        price = data["price"]
        try:
            price_val = float(price)
            if price_val < 0:
                return error_response("Field 'price' must be a non-negative number.", 400)
            patch_fields["price"] = price_val
        except (ValueError, TypeError):
            return error_response("Field 'price' must be numeric.", 400)

    if "stock" in data:
        stock = data["stock"]
        try:
            if isinstance(stock, float) and not stock.is_integer():
                raise ValueError
            stock_val = int(stock)
            if stock_val < 0:
                return error_response("Field 'stock' must be a non-negative integer.", 400)
            patch_fields["stock"] = stock_val
        except (ValueError, TypeError):
            return error_response("Field 'stock' must be an integer.", 400)

    if not patch_fields:
        return error_response("No valid fields provided for update.", 400)

    updated_item = inventory_data.update_item(item_id, patch_fields)
    return jsonify(updated_item), 200

@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    """Deletes an item from the inventory."""
    success = inventory_data.delete_item(item_id)
    if not success:
        return error_response(f"Inventory item with ID {item_id} not found.", 404)
    return jsonify({"message": f"Inventory item with ID {item_id} has been deleted."}), 200

@app.route("/external/product/<barcode>", methods=["GET"])
def get_external_product(barcode):
    """Fetches product from OpenFoodFacts by barcode."""
    product = api_helpers.fetch_product_by_barcode(barcode)
    if not product:
        return error_response(f"Product with barcode {barcode} not found on OpenFoodFacts.", 404)
    return jsonify(product), 200

@app.route("/external/search", methods=["GET"])
def search_external_products():
    """Searches products on OpenFoodFacts by name query."""
    query = request.args.get("q", "").strip()
    if not query:
        return error_response("Query parameter 'q' is required for product search.", 400)
    products = api_helpers.search_products_by_name(query)
    return jsonify(products), 200

if __name__ == "__main__":
    app.run(debug=True, port=5000)
