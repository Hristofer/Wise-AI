"""FoodWise AI - a small local Flask application for household grocery management.

Start from the project folder with: python frontend/app.py
Open: http://127.0.0.1:5000
"""

import os
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, jsonify, render_template, request

# Add the frontend folder to Python's import path so the existing AI folder can be reused.
FRONTEND_FOLDER = Path(__file__).resolve().parent
PROJECT_FOLDER = FRONTEND_FOLDER.parent
sys.path.insert(0, str(FRONTEND_FOLDER))

from ai.forecast import make_forecast  # noqa: E402

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["JSON_SORT_KEYS"] = False
DATABASE_FILE = PROJECT_FOLDER / "database" / "foodwise.db"

CATEGORIES = ["Dairy", "Meat & Fish", "Vegetables", "Fruit", "Bakery", "Grains & Pasta", "Drinks", "Frozen Food", "Other"]


def connect_db():
    """Open the local SQLite database and allow rows to be read by column name."""
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def setup_database():
    """Create the tables and a few example products the first time the app runs."""
    with connect_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Other',
                quantity REAL NOT NULL DEFAULT 0,
                unit TEXT NOT NULL DEFAULT 'pcs',
                price REAL NOT NULL DEFAULT 0,
                purchase_date TEXT,
                expiry_date TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS consumption (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                week_number INTEGER NOT NULL,
                amount REAL NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS shopping_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                quantity REAL NOT NULL DEFAULT 1,
                unit TEXT NOT NULL DEFAULT 'pcs',
                done INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'manual'
            );
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL
            );
        """)
        count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            examples = [
                ("Milk", "Dairy", 2.0, "L", 1.49, 5),
                ("Eggs", "Dairy", 6.0, "pcs", 2.79, 10),
                ("Chicken breast", "Meat & Fish", 0.6, "kg", 6.50, 2),
                ("Spinach", "Vegetables", 1.0, "bag", 1.79, 2),
                ("Bananas", "Fruit", 5.0, "pcs", 1.99, 4),
                ("Bread", "Bakery", 1.0, "loaf", 1.69, 3),
                ("Pasta", "Grains & Pasta", 1.0, "pack", 1.25, 180),
                ("Greek yoghurt", "Dairy", 0.5, "kg", 2.49, 6),
            ]
            for name, category, quantity, unit, price, days_left in examples:
                purchase = date.today() - timedelta(days=2)
                expiry = date.today() + timedelta(days=days_left)
                cursor = db.execute(
                    "INSERT INTO products (name, category, quantity, unit, price, purchase_date, expiry_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (name, category, quantity, unit, price, purchase.isoformat(), expiry.isoformat()),
                )
                # Four weeks of sample consumption allow the existing Linear Regression model to run.
                histories = {
                    "Milk": [1.4, 1.6, 1.7, 1.8], "Eggs": [5, 5, 6, 6],
                    "Chicken breast": [0.35, 0.4, 0.45, 0.5], "Spinach": [0.7, 0.8, 0.8, 0.9],
                    "Bananas": [4, 4, 5, 5], "Bread": [1, 1, 1.2, 1.2],
                    "Pasta": [0.25, 0.3, 0.3, 0.35], "Greek yoghurt": [0.3, 0.35, 0.4, 0.4],
                }
                for week, amount in enumerate(histories[name]):
                    db.execute("INSERT INTO consumption (product_id, week_number, amount) VALUES (?, ?, ?)", (cursor.lastrowid, week, amount))
        recipe_count = db.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        if recipe_count == 0:
            recipes = [
                ("Creamy spinach pasta", "A quick pasta with spinach and yoghurt.", "Pasta,Spinach,Greek yoghurt", "1. Cook pasta. 2. Warm spinach in a pan. 3. Stir in yoghurt and season. 4. Mix with pasta."),
                ("Chicken and rice bowl", "A simple filling lunch or dinner.", "Chicken breast,Brown rice,Vegetables", "1. Cook rice. 2. Cook chicken fully in a pan. 3. Add vegetables and cook until tender. 4. Serve together."),
                ("Banana pancakes", "Easy pancakes using ripe bananas.", "Bananas,Eggs,Milk", "1. Mash one banana. 2. Mix with eggs and a splash of milk. 3. Cook small pancakes in a lightly oiled pan."),
                ("Egg and spinach toast", "A fast breakfast using everyday ingredients.", "Eggs,Spinach,Bread", "1. Toast the bread. 2. Wilt spinach in a pan. 3. Cook an egg and serve on the toast."),
            ]
            db.executemany("INSERT INTO recipes (name, description, ingredients, instructions) VALUES (?, ?, ?, ?)", recipes)


def product_rows():
    with connect_db() as db:
        rows = db.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [dict(row) for row in rows]


def make_ai_products():
    """Convert household products into the simple format used by the existing AI implementation."""
    products = product_rows()
    result = []
    with connect_db() as db:
        for product in products:
            history_rows = db.execute("SELECT amount FROM consumption WHERE product_id = ? ORDER BY week_number", (product["id"],)).fetchall()
            history = [float(row[0]) for row in history_rows]
            result.append({
                "barcode": str(product["id"]), "name": product["name"], "minimum": 0.5,
                "lastWeeks": history,
                "batches": [{"qty": float(product["quantity"]), "date": product["expiry_date"]}],
            })
    return result


def json_error(message, status=400):
    return jsonify({"error": message}), status


@app.get("/")
def home():
    return render_template("index.html", categories=CATEGORIES)


@app.get("/api/state")
def state():
    products = product_rows()
    with connect_db() as db:
        shopping = [dict(row) for row in db.execute("SELECT * FROM shopping_items ORDER BY done, id DESC").fetchall()]
        recipes = [dict(row) for row in db.execute("SELECT * FROM recipes ORDER BY name").fetchall()]
    total_value = sum(item["quantity"] * item["price"] for item in products)
    expiring = [item for item in products if item["expiry_date"] and 0 <= (date.fromisoformat(item["expiry_date"]) - date.today()).days <= 7]
    expired = [item for item in products if item["expiry_date"] and (date.fromisoformat(item["expiry_date"]) - date.today()).days < 0]
    forecast_data = make_forecast(make_ai_products(), [])
    return jsonify({
        "products": products, "shopping": shopping, "recipes": recipes,
        "summary": {"productCount": len(products), "expiringCount": len(expiring), "expiredCount": len(expired), "estimatedValue": round(total_value, 2)},
        "expiring": expiring, "expired": expired, "forecast": forecast_data,
    })


@app.post("/api/products")
def add_product():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "Other")).strip()
    unit = str(data.get("unit", "pcs")).strip()
    try:
        quantity = float(data.get("quantity", 0))
        price = float(data.get("price", 0) or 0)
    except (TypeError, ValueError):
        return json_error("Quantity and price must be numbers.")
    if not name or quantity < 0 or price < 0 or not unit:
        return json_error("Enter a product name and valid non-negative quantity and price.")
    purchase_date = data.get("purchase_date") or date.today().isoformat()
    expiry_date = data.get("expiry_date") or None
    try:
        date.fromisoformat(purchase_date)
        if expiry_date:
            date.fromisoformat(expiry_date)
    except ValueError:
        return json_error("Please enter dates in the correct format.")
    with connect_db() as db:
        cursor = db.execute("INSERT INTO products (name, category, quantity, unit, price, purchase_date, expiry_date) VALUES (?, ?, ?, ?, ?, ?, ?)", (name, category, quantity, unit, price, purchase_date, expiry_date))
        product_id = cursor.lastrowid
        # New products start with no consumption history. Users can add weekly consumption below.
    return jsonify({"id": product_id, "message": "Product added."}), 201


@app.put("/api/products/<int:product_id>")
def update_product(product_id):
    data = request.get_json(silent=True) or {}
    try:
        quantity = float(data.get("quantity", 0))
        price = float(data.get("price", 0) or 0)
    except (TypeError, ValueError):
        return json_error("Quantity and price must be numbers.")
    name = str(data.get("name", "")).strip()
    expiry_date = data.get("expiry_date") or None
    if not name or quantity < 0 or price < 0:
        return json_error("Enter a name and valid non-negative values.")
    if expiry_date:
        try:
            date.fromisoformat(expiry_date)
        except ValueError:
            return json_error("Please enter a valid expiration date.")
    with connect_db() as db:
        cursor = db.execute("UPDATE products SET name=?, category=?, quantity=?, unit=?, price=?, expiry_date=? WHERE id=?", (name, data.get("category", "Other"), quantity, data.get("unit", "pcs"), price, expiry_date, product_id))
        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)
    return jsonify({"message": "Product updated."})


@app.delete("/api/products/<int:product_id>")
def delete_product(product_id):
    with connect_db() as db:
        cursor = db.execute("DELETE FROM products WHERE id=?", (product_id,))
        if cursor.rowcount == 0:
            return json_error("Product not found.", 404)
    return jsonify({"message": "Product deleted."})


@app.post("/api/products/<int:product_id>/consumption")
def add_consumption(product_id):
    data = request.get_json(silent=True) or {}
    try:
        amount = float(data.get("amount", 0))
        week = int(data.get("week_number", -1))
    except (TypeError, ValueError):
        return json_error("Enter a valid amount and week number.")
    if amount <= 0:
        return json_error("Consumption must be greater than zero.")
    with connect_db() as db:
        product = db.execute("SELECT id, quantity FROM products WHERE id=?", (product_id,)).fetchone()
        if product is None:
            return json_error("Product not found.", 404)
        if amount > product["quantity"]:
            return json_error("Consumption cannot be greater than the current quantity.")
        if week < 0:
            latest = db.execute("SELECT MAX(week_number) FROM consumption WHERE product_id=?", (product_id,)).fetchone()[0]
            week = 0 if latest is None else latest + 1
        db.execute("INSERT INTO consumption (product_id, week_number, amount) VALUES (?, ?, ?)", (product_id, week, amount))
        db.execute("UPDATE products SET quantity=quantity-? WHERE id=?", (amount, product_id))
    return jsonify({"message": "Consumption recorded."}), 201


@app.get("/api/forecast")
def forecast():
    return jsonify(make_forecast(make_ai_products(), []))


@app.post("/api/shopping")
def add_shopping_item():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    try:
        quantity = float(data.get("quantity", 1))
    except (TypeError, ValueError):
        return json_error("Enter a valid quantity.")
    if not name or quantity <= 0:
        return json_error("Enter a product name and a quantity greater than zero.")
    with connect_db() as db:
        db.execute("INSERT INTO shopping_items (name, quantity, unit, source) VALUES (?, ?, ?, 'manual')", (name, quantity, data.get("unit", "pcs")))
    return jsonify({"message": "Added to shopping list."}), 201


@app.post("/api/shopping/generate")
def generate_shopping():
    forecasts = make_forecast(make_ai_products(), [])["forecasts"]
    added = 0
    with connect_db() as db:
        for row in forecasts:
            if row["status"] == "ok" and row["toBuy"] and row["toBuy"] > 0:
                exists = db.execute("SELECT id FROM shopping_items WHERE lower(name)=lower(?) AND done=0", (row["name"],)).fetchone()
                if not exists:
                    product = db.execute("SELECT unit FROM products WHERE id=?", (int(row["productId"]),)).fetchone()
                    db.execute("INSERT INTO shopping_items (name, quantity, unit, source) VALUES (?, ?, ?, 'AI')", (row["name"], row["toBuy"], product["unit"]))
                    added += 1
    return jsonify({"message": f"AI added {added} recommendation(s) to your list."})


@app.post("/api/shopping/<int:item_id>/toggle")
def toggle_shopping(item_id):
    with connect_db() as db:
        item = db.execute("SELECT * FROM shopping_items WHERE id=?", (item_id,)).fetchone()
        if item is None:
            return json_error("Shopping item not found.", 404)
        if item["done"]:
            return json_error("This item is already marked as purchased. Remove it if you no longer need it.")
        db.execute("UPDATE shopping_items SET done=1 WHERE id=?", (item_id,))
        # When an item is marked purchased, add it to the kitchen if a matching product exists.
        product = db.execute("SELECT id FROM products WHERE lower(name)=lower(?)", (item["name"],)).fetchone()
        if product:
            db.execute("UPDATE products SET quantity=quantity+? WHERE id=?", (item["quantity"], product["id"]))
        else:
            db.execute("INSERT INTO products (name, category, quantity, unit, price, purchase_date) VALUES (?, 'Other', ?, ?, 0, ?)", (item["name"], item["quantity"], item["unit"], date.today().isoformat()))
    return jsonify({"message": "Shopping list updated."})


@app.delete("/api/shopping/<int:item_id>")
def delete_shopping(item_id):
    with connect_db() as db:
        db.execute("DELETE FROM shopping_items WHERE id=?", (item_id,))
    return jsonify({"message": "Item removed."})


@app.get("/api/recipes")
def get_recipes():
    with connect_db() as db:
        recipes = [dict(row) for row in db.execute("SELECT * FROM recipes ORDER BY name").fetchall()]
    products = product_rows()
    available = {item["name"].lower() for item in products if item["quantity"] > 0}
    for recipe in recipes:
        ingredients = [name.strip() for name in recipe["ingredients"].split(",")]
        recipe["available"] = [name for name in ingredients if name.lower() in available]
        recipe["missing"] = [name for name in ingredients if name.lower() not in available]
        recipe["match"] = round(len(recipe["available"]) / len(ingredients) * 100) if ingredients else 0
    return jsonify({"recipes": recipes})


@app.get("/api/health")
def health():
    return jsonify({"status": "FoodWise AI is running locally"})


setup_database()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
