"""Small integration tests for the local FoodWise Flask application."""
import importlib
import os
import tempfile

import pytest

import app as app_module


@pytest.fixture
def site():
    temporary = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temporary.close()
    app_module.DATABASE_FILE = app_module.Path(temporary.name)
    app_module.setup_database()
    app_module.app.config["TESTING"] = True
    yield app_module
    os.unlink(temporary.name)


@pytest.fixture
def client(site):
    return site.app.test_client()


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"FoodWise AI" in response.data


def test_state_has_sample_products(client):
    response = client.get("/api/state")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data["products"]) >= 5
    assert data["summary"]["productCount"] == len(data["products"])


def test_add_edit_and_delete_product(client):
    created = client.post("/api/products", json={"name": "Oat milk", "category": "Dairy", "quantity": 2, "unit": "L", "price": 1.5})
    assert created.status_code == 201
    product_id = created.get_json()["id"]
    edited = client.put(f"/api/products/{product_id}", json={"name": "Oat milk", "category": "Dairy", "quantity": 3, "unit": "L", "price": 1.5})
    assert edited.status_code == 200
    assert client.delete(f"/api/products/{product_id}").status_code == 200


def test_shopping_list_can_add_and_mark_purchased(client):
    added = client.post("/api/shopping", json={"name": "Tomatoes", "quantity": 2, "unit": "pcs"})
    assert added.status_code == 201
    item = client.get("/api/state").get_json()["shopping"][0]
    assert item["name"] == "Tomatoes"
    assert client.post(f"/api/shopping/{item['id']}/toggle").status_code == 200


def test_forecast_endpoint_uses_existing_ai(client):
    response = client.get("/api/forecast")
    assert response.status_code == 200
    forecasts = response.get_json()["forecasts"]
    assert forecasts
    assert all(row["predictionModel"] == "Linear Regression" for row in forecasts)
    assert all(row["riskModel"] == "Decision Tree Classifier" for row in forecasts)
