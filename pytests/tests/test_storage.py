"""Tests for file handling and json persistence."""

import pytest
from conftest import application, read_json

# ---------------------------------------------------------------------------
# File handling and JSON persistence
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "filename, expected",
    [
        ("photo.png", True),
        ("PHOTO.JPG", True),
        ("image.jpeg", True),
        ("animation.gif", True),
        ("image.webp", True),
        ("clip.mp4", True),
        ("clip.webm", True),
        ("sound.ogg", True),
        ("document.pdf", False),
        ("no_extension", False),
        ("", False),
    ],
)
def test_allowed_file(filename, expected):
    assert application.allowed_file(filename) is expected


def test_read_products_returns_saved_data(app_env, products):
    assert application.read_products() == products


def test_write_products_saves_data(app_env):
    data = [{"id": "new", "name": "New Product"}]
    application.write_products(data)
    assert read_json(app_env["products_path"]) == data


def test_read_products_returns_empty_when_file_missing(app_env, monkeypatch):
    missing = app_env["tmp_path"] / "missing-products.json"
    monkeypatch.setattr(application, "DATA_PATH", str(missing))
    assert application.read_products() == []


def test_read_orders_returns_saved_data(app_env, orders):
    assert application.read_orders() == orders


def test_write_orders_saves_data(app_env):
    data = [{"id": "new-order", "total": 25}]
    application.write_orders(data)
    assert read_json(app_env["orders_path"]) == data


def test_read_orders_returns_empty_when_file_missing(app_env, monkeypatch):
    missing = app_env["tmp_path"] / "missing-orders.json"
    monkeypatch.setattr(application, "ORDERS_PATH", str(missing))
    assert application.read_orders() == []


def test_read_calling_codes_returns_saved_data(app_env, codes):
    assert application.read_calling_codes() == codes


def test_write_calling_codes_saves_data(app_env):
    data = [{"code": "+44", "name": "United Kingdom"}]
    application.write_calling_codes(data)
    assert read_json(app_env["codes_path"]) == data


def test_read_calling_codes_returns_empty_when_file_missing(app_env, monkeypatch):
    missing = app_env["tmp_path"] / "missing-codes.json"
    monkeypatch.setattr(application, "CALLING_CODES_PATH", str(missing))
    assert application.read_calling_codes() == []
