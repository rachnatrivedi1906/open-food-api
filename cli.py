import sys
import os
import requests

# Base URL configured via environment variable or default to localhost
API_BASE_URL = os.environ.get("INVENTORY_API_URL", "http://127.0.0.1:5000")

def print_help():
    """Print help menu with available commands."""
    help_text = """
Inventory Management System CLI
==============================
Usage:
  python cli.py list
  python cli.py view <id>
  python cli.py add
  python cli.py update <id>
  python cli.py delete <id>
  python cli.py search-api <barcode or name>
  python cli.py import-api <barcode or name>

Commands:
  list                      List all inventory items in a formatted table
  view <id>                 Display details of a specific inventory item
  add                       Interactively create a new inventory item
  update <id>               Interactively update fields of an inventory item
  delete <id>               Delete an inventory item (requires confirmation)
  search-api <term>         Query OpenFoodFacts for a product by barcode or name
  import-api <term>         Fetch from OpenFoodFacts and import into local inventory
"""
    print(help_text)

def handle_request_error(e):
    """Handle connection and request exceptions gracefully."""
    print("\nError: Failed to connect to the Flask API.")
    print("Please make sure the Flask server is running at:")
    print(f"  {API_BASE_URL}")
    print(f"Technical detail: {e}\n")

def get_input(prompt, required=False, default=None):
    """Get validated user input from terminal."""
    while True:
        val = input(prompt).strip()
        if not val:
            if default is not None:
                return default
            if required:
                print("Error: This field is required. Please enter a value.")
                continue
            return ""
        return val

def get_float_input(prompt, required=False, default=None):
    """Get validated float input from terminal."""
    while True:
        val = get_input(prompt, required, default)
        if val == "" and not required:
            return None
        try:
            float_val = float(val)
            if float_val < 0:
                print("Error: Price must be a non-negative number.")
                continue
            return float_val
        except ValueError:
            print("Error: Please enter a valid numeric value.")

def get_int_input(prompt, required=False, default=None):
    """Get validated integer input from terminal."""
    while True:
        val = get_input(prompt, required, default)
        if val == "" and not required:
            return None
        try:
            int_val = int(val)
            if int_val < 0:
                print("Error: Stock must be a non-negative integer.")
                continue
            return int_val
        except ValueError:
            print("Error: Please enter a valid integer.")

def display_product_card(item, title="Product Details"):
    """Prints a product's details in a clean card format."""
    print("\n" + "-" * 50)
    print(f" {title} (ID: {item.get('id', 'N/A')})")
    print("-" * 50)
    print(f" Name:        {item.get('product_name', 'Unknown')}")
    print(f" Brand:       {item.get('brand', 'Unknown')}")
    print(f" Barcode:     {item.get('barcode', 'N/A')}")
    print(f" Category:    {item.get('category', 'Uncategorized')}")
    print(f" Price:       ${item.get('price', 0.0):.2f}")
    print(f" Stock:       {item.get('stock', 0)}")
    print(f" Nutri-Score: {item.get('nutriscore_grade', 'unknown').upper()}")
    print(f" Image URL:   {item.get('image_url', 'None')}")
    print(f" Ingredients: {item.get('ingredients', 'Not listed')}")
    print("-" * 50 + "\n")

# --- Commands ---

def cmd_list():
    """List all inventory items."""
    try:
        res = requests.get(f"{API_BASE_URL}/inventory", timeout=5)
        if res.status_code != 200:
            print(f"Error (HTTP {res.status_code}): {res.json().get('error', 'Failed to fetch inventory.')}")
            return
        
        items = res.json()
        if not items:
            print("\nInventory is currently empty.\n")
            return
        
        # Display as a table
        print(f"\n{'ID':<4} | {'Product Name':<28} | {'Brand':<15} | {'Price':<7} | {'Stock':<5} | {'Category':<12}")
        print("-" * 82)
        for item in items:
            name = item['product_name']
            if len(name) > 25:
                name = name[:22] + "..."
            brand = item.get('brand', '')
            if len(brand) > 12:
                brand = brand[:9] + "..."
            
            price = f"${item.get('price', 0.0):.2f}"
            stock = str(item.get('stock', 0))
            category = item.get('category', '')
            if len(category) > 12:
                category = category[:9] + "..."
            
            print(f"{item['id']:<4} | {name:<28} | {brand:<15} | {price:<7} | {stock:<5} | {category:<12}")
        print()

    except requests.RequestException as e:
        handle_request_error(e)

def cmd_view(item_id):
    """View details of a single item."""
    try:
        res = requests.get(f"{API_BASE_URL}/inventory/{item_id}", timeout=5)
        if res.status_code == 404:
            print(f"\nError: Inventory item with ID '{item_id}' not found.\n")
            return
        elif res.status_code != 200:
            print(f"Error (HTTP {res.status_code}): {res.json().get('error', 'Failed to fetch item.')}")
            return

        display_product_card(res.json())

    except requests.RequestException as e:
        handle_request_error(e)

def cmd_add():
    """Create a new item interactively."""
    print("\n--- Create New Inventory Item ---")
    product_name = get_input("Product Name (Required): ", required=True)
    brand = get_input("Brand: ")
    barcode = get_input("Barcode: ")
    ingredients = get_input("Ingredients: ")
    price = get_float_input("Price (Required): ", required=True)
    stock = get_int_input("Stock (Required): ", required=True)
    category = get_input("Category: ")
    
    payload = {
        "product_name": product_name,
        "brand": brand,
        "barcode": barcode,
        "ingredients": ingredients,
        "price": price,
        "stock": stock,
        "category": category
    }

    try:
        res = requests.post(f"{API_BASE_URL}/inventory", json=payload, timeout=5)
        if res.status_code == 201:
            item = res.json()
            print(f"\nSuccess: Item successfully added! ID assigned: {item['id']}")
            display_product_card(item)
        else:
            print(f"\nError (HTTP {res.status_code}): {res.json().get('error', 'Failed to add item.')}\n")
    except requests.RequestException as e:
        handle_request_error(e)

def cmd_update(item_id):
    """Update fields of an existing item interactively."""
    try:
        # Fetch current values first
        res = requests.get(f"{API_BASE_URL}/inventory/{item_id}", timeout=5)
        if res.status_code == 404:
            print(f"\nError: Inventory item with ID '{item_id}' not found.\n")
            return
        elif res.status_code != 200:
            print(f"Error (HTTP {res.status_code}): {res.json().get('error', 'Failed to retrieve item.')}")
            return

        current_item = res.json()
        print(f"\n--- Update Item (ID: {item_id}) ---")
        print("Press [Enter] to keep the current value in brackets.")

        product_name = get_input(f"Product Name [{current_item['product_name']}]: ", default=current_item['product_name'])
        brand = get_input(f"Brand [{current_item.get('brand', '')}]: ", default=current_item.get('brand', ''))
        barcode = get_input(f"Barcode [{current_item.get('barcode', '')}]: ", default=current_item.get('barcode', ''))
        ingredients = get_input(f"Ingredients [{current_item.get('ingredients', '')}]: ", default=current_item.get('ingredients', ''))
        
        # Keep numeric defaults clean
        price = get_float_input(f"Price [${current_item['price']:.2f}]: ", default=str(current_item['price']))
        stock = get_int_input(f"Stock [{current_item['stock']}]: ", default=str(current_item['stock']))
        
        category = get_input(f"Category [{current_item.get('category', '')}]: ", default=current_item.get('category', ''))

        payload = {
            "product_name": product_name,
            "brand": brand,
            "barcode": barcode,
            "ingredients": ingredients,
            "price": price,
            "stock": stock,
            "category": category
        }

        res_patch = requests.patch(f"{API_BASE_URL}/inventory/{item_id}", json=payload, timeout=5)
        if res_patch.status_code == 200:
            print(f"\nSuccess: Item with ID {item_id} successfully updated.")
            display_product_card(res_patch.json())
        else:
            print(f"\nError (HTTP {res_patch.status_code}): {res_patch.json().get('error', 'Failed to update item.')}\n")

    except requests.RequestException as e:
        handle_request_error(e)

def cmd_delete(item_id):
    """Delete an item with confirmation."""
    try:
        # Check if item exists first
        res = requests.get(f"{API_BASE_URL}/inventory/{item_id}", timeout=5)
        if res.status_code == 404:
            print(f"\nError: Inventory item with ID '{item_id}' not found.\n")
            return
        elif res.status_code != 200:
            print(f"Error (HTTP {res.status_code}): {res.json().get('error', 'Failed to query item.')}")
            return

        current_item = res.json()
        print(f"\nWARNING: You are about to delete '{current_item['product_name']}' (ID: {item_id}).")
        confirm = get_input("Are you sure you want to delete this item? (y/N): ").lower()
        
        if confirm in ("y", "yes"):
            res_del = requests.delete(f"{API_BASE_URL}/inventory/{item_id}", timeout=5)
            if res_del.status_code == 200:
                print(f"\nSuccess: {res_del.json().get('message')}\n")
            else:
                print(f"\nError (HTTP {res_del.status_code}): {res_del.json().get('error', 'Failed to delete item.')}\n")
        else:
            print("\nDeletion cancelled.\n")

    except requests.RequestException as e:
        handle_request_error(e)

def search_external(term):
    """Queries Flask endpoints for OpenFoodFacts products."""
    # Check if term is numeric (potential barcode)
    if term.isdigit() and len(term) >= 8:
        try:
            res = requests.get(f"{API_BASE_URL}/external/product/{term}", timeout=10)
            if res.status_code == 200:
                return [res.json()], True  # Return as list, is_single=True
        except requests.RequestException:
            pass

    # Call name search API (fallback or non-numeric)
    try:
        res = requests.get(f"{API_BASE_URL}/external/search", params={"q": term}, timeout=10)
        if res.status_code == 200:
            return res.json(), False  # Return list, is_single=False
    except requests.RequestException as e:
        handle_request_error(e)
        return [], False

    return [], False

def cmd_search_api(term):
    """Query OpenFoodFacts and print products found."""
    print(f"\nSearching OpenFoodFacts for '{term}'...")
    products, is_single = search_external(term)

    if not products:
        print(f"\nNo products found on OpenFoodFacts for search term: '{term}'.\n")
        return

    if is_single:
        # Display the single card
        display_product_card(products[0], title="OpenFoodFacts Barcode Match")
    else:
        print(f"\nFound {len(products)} matching products:")
        print("-" * 70)
        for idx, p in enumerate(products, 1):
            print(f" {idx}. {p['product_name']} [Brand: {p['brand']}]")
            print(f"    Barcode: {p['barcode']} | Category: {p['category']} | Nutri-Score: {p['nutriscore_grade'].upper()}")
            print("-" * 70)
        print()

def cmd_import_api(term):
    """Fetch product from OpenFoodFacts and import to inventory."""
    print(f"\nSearching OpenFoodFacts to import '{term}'...")
    products, is_single = search_external(term)

    if not products:
        print(f"\nNo products found on OpenFoodFacts for: '{term}'. Cannot import.\n")
        return

    selected_product = None

    if is_single:
        selected_product = products[0]
        display_product_card(selected_product, title="OpenFoodFacts Barcode Match")
    else:
        print(f"\nSelect a product to import:")
        print("-" * 70)
        for idx, p in enumerate(products, 1):
            print(f" {idx}. {p['product_name']} [Brand: {p['brand']}]")
            print(f"    Barcode: {p['barcode']} | Category: {p['category']} | Nutri-Score: {p['nutriscore_grade'].upper()}")
            print("-" * 70)
        
        sel = get_input(f"Enter product number to import (1-{len(products)}, or Enter to cancel): ")
        if not sel:
            print("\nImport cancelled.\n")
            return
        
        try:
            idx = int(sel)
            if 1 <= idx <= len(products):
                selected_product = products[idx - 1]
            else:
                print("\nError: Invalid selection index. Import cancelled.\n")
                return
        except ValueError:
            print("\nError: Selection must be a number. Import cancelled.\n")
            return

    # Prompt to import
    confirm = get_input(f"\nImport '{selected_product['product_name']}' into local inventory? (y/N): ").lower()
    if confirm not in ("y", "yes"):
        print("\nImport cancelled.\n")
        return

    print("\n--- Enter local details for import ---")
    price = get_float_input("Price (Required): ", required=True)
    stock = get_int_input("Stock (Required): ", required=True)

    # Merge fields
    payload = dict(selected_product)
    payload["price"] = price
    payload["stock"] = stock

    try:
        res = requests.post(f"{API_BASE_URL}/inventory", json=payload, timeout=5)
        if res.status_code == 201:
            item = res.json()
            print(f"\nSuccess: Product successfully imported! New ID: {item['id']}")
            display_product_card(item, title="Imported Inventory Item")
        else:
            print(f"\nError (HTTP {res.status_code}): {res.json().get('error', 'Failed to import product.')}\n")
    except requests.RequestException as e:
        handle_request_error(e)

# --- Main CLI Entrypoint ---

def main():
    if len(sys.argv) < 2:
        print_help()
        sys.exit(0)

    cmd = sys.argv[1].lower()

    if cmd == "list":
        cmd_list()
    elif cmd == "view":
        if len(sys.argv) < 3:
            print("\nError: Command 'view' requires an ID. Example: python cli.py view 1\n")
            sys.exit(1)
        cmd_view(sys.argv[2])
    elif cmd == "add":
        cmd_add()
    elif cmd == "update":
        if len(sys.argv) < 3:
            print("\nError: Command 'update' requires an ID. Example: python cli.py update 1\n")
            sys.exit(1)
        cmd_update(sys.argv[2])
    elif cmd == "delete":
        if len(sys.argv) < 3:
            print("\nError: Command 'delete' requires an ID. Example: python cli.py delete 1\n")
            sys.exit(1)
        cmd_delete(sys.argv[2])
    elif cmd == "search-api":
        if len(sys.argv) < 3:
            print("\nError: Command 'search-api' requires a barcode or search term. Example: python cli.py search-api milk\n")
            sys.exit(1)
        # Handle spaced search terms (e.g. "almond milk")
        term = " ".join(sys.argv[2:])
        cmd_search_api(term)
    elif cmd == "import-api":
        if len(sys.argv) < 3:
            print("\nError: Command 'import-api' requires a barcode or search term. Example: python cli.py import-api 737628064502\n")
            sys.exit(1)
        # Handle spaced search terms
        term = " ".join(sys.argv[2:])
        cmd_import_api(term)
    else:
        print(f"\nError: Unknown command '{cmd}'.")
        print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
