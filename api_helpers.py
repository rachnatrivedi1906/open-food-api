import requests

USER_AGENT = "InventoryManagementApp/1.0 (Python Flask App; contact: admin@example.com)"

def _format_product(product, default_barcode=""):
    """
    Format raw OpenFoodFacts product JSON into our clean standard inventory structure.
    Handles missing values gracefully with safe fallbacks.
    """
    if not product:
        return None

    # Clean categories list (take the first category for simplicity, or fall back)
    categories = product.get("categories", "")
    category = "Uncategorized"
    if categories:
        parts = [p.strip() for p in categories.split(",") if p.strip()]
        if parts:
            category = parts[0]

    return {
        "product_name": product.get("product_name") or product.get("product_name_en") or "Unknown Product",
        "brand": product.get("brands") or "Unknown Brand",
        "barcode": product.get("code") or default_barcode,
        "ingredients": product.get("ingredients_text") or "Ingredients not listed",
        "category": category,
        "nutriscore_grade": product.get("nutriscore_grade") or "unknown",
        "image_url": product.get("image_url") or product.get("image_front_url") or ""
    }

def fetch_product_by_barcode(barcode):
    """
    Fetches product information from OpenFoodFacts using a barcode.
    Returns a formatted dictionary if found, or None if not found or on error.
    """
    if not barcode or not str(barcode).strip().isdigit():
        return None

    url = f"https://world.openfoodfacts.org/api/v3/product/{barcode}.json"
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None

        data = response.json()
        # OpenFoodFacts v3 returns status in ('success', 'found') or status_code 1/0
        status = data.get("status")
        if status not in (1, "1", "success", "found") and not data.get("product"):
            return None

        product_data = data.get("product", {})
        return _format_product(product_data, default_barcode=barcode)

    except requests.RequestException:
        # Gracefully catch network errors and timeouts
        return None

def search_products_by_name(query):
    """
    Searches products on OpenFoodFacts by keyword/name.
    Returns a list of formatted product dictionaries (up to 10 results).
    """
    if not query or not str(query).strip():
        return []

    url = "https://world.openfoodfacts.org/cgi/search.pl"
    params = {
        "search_terms": query,
        "json": "1",
        "page_size": "10"
    }
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        if response.status_code != 200:
            return []

        data = response.json()
        products_list = data.get("products", [])
        
        formatted_list = []
        for p in products_list:
            formatted = _format_product(p)
            if formatted:
                formatted_list.append(formatted)
        
        return formatted_list

    except requests.RequestException:
        # Gracefully return empty list on network failure
        return []
