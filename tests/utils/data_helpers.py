"""Helpers for building deterministic test data.

The application stores everything in JSON files.  Tests never touch the real
``data/`` folder: ``conftest.py`` points the app at a temporary copy of the
files in ``tests/test_data`` and resets it before every test.  The helpers below
make it easy to describe the data a test needs.
"""
import itertools
import json
from pathlib import Path

TEST_DATA_DIR = Path(__file__).resolve().parent.parent / "test_data"
SEED_FILES = ("products.json", "orders.json", "calling_codes.json")

DEFAULT_PHONE = "9849008172"      # digits only - this is what the app stores in the session
DEFAULT_COUNTRY = "India (+91)"   # visible text of the calling-code option
DEFAULT_COUNTRY_CODE = "+91"
DEFAULT_ADDRESS = "221B Baker Street, London NW1 6XE"

_order_numbers = itertools.count(1)


def load_seed(name):
    return json.loads((TEST_DATA_DIR / name).read_text(encoding="utf-8"))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


PRODUCTS = {p["id"]: p for p in load_seed("products.json")}
WATCH = PRODUCTS["p-watch"]
BACKPACK = PRODUCTS["p-backpack"]
HEADPHONES = PRODUCTS["p-headphones"]
LAMP = PRODUCTS["p-lamp"]
HOODIE = PRODUCTS["p-hoodie"]
CASE = PRODUCTS["p-case"]


def money(value):
    """Format a number the way the storefront shows prices."""
    return f"\u20b9{value:.2f}"


def make_item(product, quantity=1):
    """Order line item in the same shape the checkout route stores."""
    return {
        "id": product["id"],
        "name": product["name"],
        "price": product["price"],
        "quantity": quantity,
        "total": round(product["price"] * quantity, 2),
    }


def make_order(items=None, **overrides):
    """Build an order dict. Pass ``rating=``/``feedback=``/``status=`` etc. to override."""
    items = items if items is not None else [make_item(WATCH)]
    order = {
        "id": str(1_700_000_000_000 + next(_order_numbers)),
        "phone": DEFAULT_PHONE,
        "items": items,
        "total": round(sum(i["total"] for i in items), 2),
        "created_at": "2026-01-01 10:00:00",
        "status": "pending",
        "address": DEFAULT_ADDRESS,
        "seen": False,
    }
    order.update(overrides)
    return order
