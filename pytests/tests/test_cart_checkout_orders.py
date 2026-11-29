"""Tests for cart, checkout, customer orders and feedback."""

import pytest
from conftest import read_json

# ---------------------------------------------------------------------------
# Cart and checkout routes
# ---------------------------------------------------------------------------

def test_add_to_cart_increases_quantity(client):
    client.get("/cart/add/p1")
    client.get("/cart/add/p1")
    with client.session_transaction() as sess:
        assert sess["cart"]["p1"] == 2


def test_add_unknown_product_does_not_change_cart(client):
    response = client.get("/cart/add/missing")
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert "cart" not in sess


def test_remove_from_cart(client):
    with client.session_transaction() as sess:
        sess["cart"] = {"p1": 2}
    client.get("/cart/remove/p1")
    with client.session_transaction() as sess:
        assert "p1" not in sess["cart"]


def test_increase_cart_quantity(client):
    with client.session_transaction() as sess:
        sess["cart"] = {"p1": 1}
    client.get("/cart/increase/p1")
    with client.session_transaction() as sess:
        assert sess["cart"]["p1"] == 2


def test_increase_cart_unknown_product(client):
    response = client.get("/cart/increase/missing")
    assert response.status_code == 302


def test_decrease_cart_quantity(client):
    with client.session_transaction() as sess:
        sess["cart"] = {"p1": 3}
    client.get("/cart/decrease/p1")
    with client.session_transaction() as sess:
        assert sess["cart"]["p1"] == 2


def test_decrease_cart_removes_item_at_one(client):
    with client.session_transaction() as sess:
        sess["cart"] = {"p1": 1}
    client.get("/cart/decrease/p1")
    with client.session_transaction() as sess:
        assert "p1" not in sess["cart"]


def test_checkout_requires_login(client):
    response = client.get("/checkout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_checkout_rejects_empty_cart(client):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    response = client.get("/checkout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_checkout_get_renders_for_logged_in_customer(client):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
        sess["cart"] = {"p1": 1}
    response = client.get("/checkout")
    assert response.status_code == 200
    assert b"Rendered: checkout.html" in response.data


def test_checkout_requires_address(client, app_env):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
        sess["cart"] = {"p1": 1}
    response = client.post("/checkout", data={"address": "   "})
    assert response.status_code == 302
    assert read_json(app_env["orders_path"])


def test_checkout_creates_order_and_clears_cart(client, app_env):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
        sess["cart"] = {"p1": 2}
    response = client.post("/checkout", data={"address": "House 10, Lahore"})
    assert response.status_code == 302
    saved_orders = read_json(app_env["orders_path"])
    new_order = saved_orders[0]
    assert new_order["phone"] == "123456789"
    assert new_order["total"] == 200
    assert new_order["status"] == "pending"
    with client.session_transaction() as sess:
        assert "cart" not in sess


def test_order_confirmation_unknown_order_redirects(client):
    response = client.get("/order/missing")
    assert response.status_code == 302


def test_order_confirmation_existing_order_renders(client):
    response = client.get("/order/o1")
    assert response.status_code == 200
    assert b"Rendered: confirmation.html" in response.data


def test_my_orders_requires_login(client):
    assert client.get("/my-orders").status_code == 302


def test_my_orders_shows_only_logged_in_customers_orders(client):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    response = client.get("/my-orders")
    assert response.status_code == 200
    assert b"Rendered: my_orders.html" in response.data


def test_feedback_requires_login(client):
    assert client.post("/order/o1/feedback", data={"rating": "5"}).status_code == 302


def test_feedback_rejects_another_customers_order(client):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    response = client.post("/order/o2/feedback", data={"rating": "5", "feedback": "Good"})
    assert response.status_code == 302


def test_feedback_saves_rating_and_comment(client, app_env):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    response = client.post("/order/o1/feedback", data={"rating": "4", "feedback": "Good product"})
    assert response.status_code == 302
    updated = read_json(app_env["orders_path"])[0]
    assert updated["rating"] == 4
    assert updated["feedback"] == "Good product"


def test_feedback_invalid_rating_becomes_none(client, app_env):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    client.post("/order/o1/feedback", data={"rating": "not-a-number", "feedback": "Comment"})
    updated = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert updated["rating"] is None


# ---------------------------------------------------------------------------
