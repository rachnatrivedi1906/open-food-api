# Flask Inventory Management REST API with OpenFoodFacts

A complete, high-quality Python Flask REST API for an Inventory Management System featuring full CRUD operations, external API integration with OpenFoodFacts, and an interactive CLI interface. This project is structured, tested, and documented to professional grade.

---

## Features

- **Inventory CRUD**: Manage a local mock inventory (create, list, view details, patch, delete) using a thread-safe in-memory Python list.
- **OpenFoodFacts Integration**: Query OpenFoodFacts by barcode or product keyword to fetch product name, brands, ingredients, categories, image URLs, and Nutri-Scores.
- **Interactive Import**: Search OpenFoodFacts, preview product details, and import them directly into the local inventory with user-defined price and stock levels.
- **Robust CLI**: A command-line client that communicates with the Flask REST API, featuring input validation, API error handling, and delete confirmation prompts.
- **Unit Testing**: Over 90% test coverage using `pytest` and `unittest.mock` to mock external API requests for stable, isolated testing.

---

## Project Structure

```text
inventory-api/
│
├── app.py                  # Flask Application & Routing
├── inventory_data.py       # Thread-safe Mock Database Array & Operations
├── api_helpers.py          # OpenFoodFacts API Request Functions
├── cli.py                  # CLI Interface Application
├── requirements.txt        # Third-party Dependencies
├── README.md               # Project Documentation
├── tests/                  # Automated Testing Suite
│   ├── test_routes.py      # Route Tests (GET, POST, PATCH, DELETE)
│   ├── test_api_helpers.py # Mocked OpenFoodFacts Helper Tests
│   ├── test_cli.py         # Mocked CLI Output & Interaction Tests
│   └── __init__.py
└── .gitignore              # Files ignored by Git
```

---

## Getting Started

### 1. Setup Environment
Ensure Python 3.8+ is installed. Clone the repository and navigate to the project directory.

Create a virtual environment and install dependencies:
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
```

### 2. Run the Flask API Server
Start the Flask application. By default, it runs on `http://127.0.0.1:5000`.
```bash
python app.py
```

### 3. Use the CLI Client
While the Flask server is running, open a separate terminal and run the CLI interface commands:
```bash
# List all items
python cli.py list

# View item details by ID
python cli.py view 1

# Add a new item interactively
python cli.py add

# Update an item interactively
python cli.py update 1

# Delete an item
python cli.py delete 1

# Search OpenFoodFacts for a product
python cli.py search-api "organic almond milk"

# Search and import an OpenFoodFacts product
python cli.py import-api 737628064502
```

---

## API Documentation

### Local Inventory Endpoints

| Method | Endpoint | Description | Expected Payload (JSON) | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| **GET** | `/inventory` | List all inventory items | None | `200 OK` |
| **GET** | `/inventory/<id>` | View details of a specific item | None | `200 OK`, `404 Not Found` |
| **POST** | `/inventory` | Add a new inventory item | `{ product_name, price, stock, [brand, category, barcode, ingredients, nutriscore_grade, image_url] }` | `201 Created`, `400 Bad Request` |
| **PATCH** | `/inventory/<id>` | Update an inventory item partially | `{ [product_name, price, stock, brand, category, barcode, ingredients, nutriscore_grade, image_url] }` | `200 OK`, `400 Bad Request`, `404 Not Found` |
| **DELETE** | `/inventory/<id>` | Delete an item from the inventory | None | `200 OK`, `404 Not Found` |

### External Integration Endpoints

| Method | Endpoint | Description | Query Parameters | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| **GET** | `/external/product/<barcode>` | Fetch product details by barcode from OpenFoodFacts | None | `200 OK`, `404 Not Found` |
| **GET** | `/external/search` | Search OpenFoodFacts products by keyword | `q=<search_term>` | `200 OK`, `400 Bad Request` |

---

## Example Request and Response

### POST `/inventory`
**Request Payload:**
```json
{
  "product_name": "Organic Almond Milk",
  "brand": "Silk",
  "barcode": "0039949001234",
  "ingredients": "Filtered water, almonds, cane sugar",
  "price": 4.99,
  "stock": 20,
  "category": "Beverages"
}
```

**Response (201 Created):**
```json
{
  "id": 6,
  "product_name": "Organic Almond Milk",
  "brand": "Silk",
  "barcode": "0039949001234",
  "ingredients": "Filtered water, almonds, cane sugar",
  "price": 4.99,
  "stock": 20,
  "category": "Beverages",
  "nutriscore_grade": "",
  "image_url": ""
}
```

---

## Running Unit Tests

This project includes unit tests for Flask routes, CLI, and API helpers. The tests use `pytest` and mock all external API requests to ensure reliability and speed.

Run the test suite:
```bash
# Run all tests
pytest

# Run tests with a coverage report
pytest --cov=.
```
All 39 tests should pass successfully.

---

## Technical Details: OpenFoodFacts API

OpenFoodFacts is a free, crowdsourced database of food products worldwide. No API key is required to query product details.
- Barcode Lookup URL: `https://world.openfoodfacts.org/api/v3/product/{barcode}.json`
- Text Search URL: `https://world.openfoodfacts.org/cgi/search.pl?search_terms={query}&json=1`
- The application sets a specific User-Agent header (recommended by OpenFoodFacts guidelines) to ensure robust request compliance.
