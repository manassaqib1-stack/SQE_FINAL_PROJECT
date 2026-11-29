"""
Pytest suite for the Flask e-commerce application.

Place this file beside your application file named app.py:
    project/
        app.py
        test_app.py

Install and run:
    pip install pytest flask
    pytest -v

The tests use temporary JSON files, so your real data files are not changed.
Templates are mocked because this test suite focuses on Flask/backend behavior.
"""

import io
import json
import sys
from pathlib import Path
import pytest

# Allow this suite to run both from the repository root and from ``pytests``.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app as application


@pytest.fixture
def products():
    return [
        {
            "id": "p1",
            "name": "Warm Jacket",
            "brand": "North",
            "description": "Soft insulated winter jacket",
            "price": 100.0,
            "imageUrl": "/jacket.jpg",
            "media": [],
        },
        {
            "id": "p2",
            "name": "Running Shoe",
            "brand": "Sport",
            "description": "Comfortable running sneaker",
            "price": 50.0,
            "imageUrl": "/shoe.jpg",
            "media": [],
        },
        {
            "id": "p3",
            "name": "Phone Case",
            "brand": "Tech",
            "description": "Protective mobile phone cover",
            "price": 20.0,
            "imageUrl": "/case.jpg",
            "media": [],
        },
    ]


@pytest.fixture
def orders():
    return [
        {
            "id": "o1",
            "phone": "123456789",
            "name": "Test Customer",
            "items": [{"id": "p1", "name": "Warm Jacket", "price": 100, "quantity": 1, "total": 100}],
            "total": 100,
            "created_at": "2026-01-02 10:00:00",
            "status": "pending",
            "address": "Lahore",
            "seen": False,
            "rating": 5,
            "feedback": "Great quality and very comfortable",
        },
        {
            "id": "o2",
            "phone": "987654321",
            "name": "Other Customer",
            "items": [{"id": "p2", "name": "Running Shoe", "price": 50, "quantity": 1, "total": 50}],
            "total": 50,
            "created_at": "2026-01-01 10:00:00",
            "status": "shipped",
            "address": "Karachi",
            "seen": True,
            "rating": 2,
            "feedback": "Bad and slow delivery",
        },
    ]


@pytest.fixture
def codes():
    return [{"code": "+92", "name": "Pakistan"}, {"code": "+1", "name": "United States"}]


@pytest.fixture
def app_env(tmp_path, monkeypatch, products, orders, codes):
    """Isolate JSON storage and configure Flask for testing."""
    products_path = tmp_path / "products.json"
    orders_path = tmp_path / "orders.json"
    codes_path = tmp_path / "calling_codes.json"

    products_path.write_text(json.dumps(products), encoding="utf-8")
    orders_path.write_text(json.dumps(orders), encoding="utf-8")
    codes_path.write_text(json.dumps(codes), encoding="utf-8")

    monkeypatch.setattr(application, "DATA_PATH", str(products_path))
    monkeypatch.setattr(application, "ORDERS_PATH", str(orders_path))
    monkeypatch.setattr(application, "CALLING_CODES_PATH", str(codes_path))
    uploads_path = tmp_path / "uploads"
    uploads_path.mkdir()
    monkeypatch.setattr(application, "UPLOAD_FOLDER", str(uploads_path))
    monkeypatch.setattr(application, "ADMIN_PASSWORD", "test-admin-password")

    # Rendering templates is not the subject of these backend tests.
    monkeypatch.setattr(
        application,
        "render_template",
        lambda template_name, **context: f"Rendered: {template_name}",
    )

    application.app.config.update(TESTING=True, SECRET_KEY="pytest-secret")
    return {
        "products_path": products_path,
        "orders_path": orders_path,
        "codes_path": codes_path,
        "tmp_path": tmp_path,
    }


@pytest.fixture
def client(app_env):
    return application.app.test_client()


@pytest.fixture
def admin_client(client):
    with client.session_transaction() as sess:
        sess["is_admin"] = True
    return client


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))
