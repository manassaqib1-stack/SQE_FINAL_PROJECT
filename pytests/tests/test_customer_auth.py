"""Tests for customer pages and authentication."""

import pytest

# ---------------------------------------------------------------------------
# Flask routes: customer-facing pages and authentication
# ---------------------------------------------------------------------------

def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Rendered: index.html" in response.data


def test_home_page_search_filter(client):
    response = client.get("/?search=warm")
    assert response.status_code == 200


def test_home_page_brand_filter(client):
    response = client.get("/?brand=North")
    assert response.status_code == 200


@pytest.mark.parametrize("sort_by", ["price_asc", "price_desc"])
def test_home_page_price_sorting(client, sort_by):
    assert client.get("/", query_string={"sort_by": sort_by}).status_code == 200


@pytest.mark.parametrize("rating_filter", ["5", "4-5", "3-4", "2-3", "1-2"])
def test_home_page_rating_filter(client, rating_filter):
    assert client.get("/", query_string={"rating_filter": rating_filter}).status_code == 200


def test_product_detail_page_renders(client):
    response = client.get("/product/p1")
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert sess["last_viewed_product_id"] == "p1"


def test_product_detail_unknown_product_redirects(client):
    response = client.get("/product/missing")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_support_get_page_renders(client):
    assert client.get("/support").status_code == 200


def test_support_post_saves_conversation_in_session(client):
    response = client.post("/support", data={"question": "Can I return this?"})
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert len(sess["support_history"]) == 1
        assert "7 days" in sess["support_history"][0]["answer"]


def test_support_history_is_limited_to_six_entries(client):
    with client.session_transaction() as sess:
        sess["support_history"] = [{"question": str(i), "answer": "old"} for i in range(6)]
    client.post("/support", data={"question": "new question"})
    with client.session_transaction() as sess:
        assert len(sess["support_history"]) == 6


def test_login_get_page_renders(client):
    assert client.get("/login").status_code == 200


@pytest.mark.parametrize("phone", ["", "12345", "12-34"])
def test_login_rejects_invalid_phone(client, phone):
    response = client.post("/login", data={"phone": phone, "country_code": "+92"})
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert "phone" not in sess


def test_login_accepts_valid_phone_and_removes_non_digits(client):
    response = client.post("/login", data={"phone": "+92 300-1234567", "country_code": "+92"})
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert sess["phone"] == "923001234567"
        assert sess["country_code"] == "+92"


def test_login_redirects_to_saved_next_url(client):
    with client.session_transaction() as sess:
        sess["next"] = "/checkout"
    response = client.post("/login", data={"phone": "123456789"})
    assert response.headers["Location"].endswith("/checkout")


def test_logout_clears_phone(client):
    with client.session_transaction() as sess:
        sess["phone"] = "123456789"
    client.get("/logout")
    with client.session_transaction() as sess:
        assert "phone" not in sess


def test_admin_login_get_page_renders(client):
    assert client.get("/admin/login").status_code == 200


def test_admin_login_rejects_wrong_password(client):
    response = client.post("/admin/login", data={"password": "wrong"})
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert "is_admin" not in sess


def test_admin_login_accepts_correct_password(client):
    response = client.post("/admin/login", data={"password": "test-admin-password"})
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert sess["is_admin"] is True


def test_admin_login_redirects_to_saved_admin_page(client):
    with client.session_transaction() as sess:
        sess["next_admin"] = "/admin/products"
    response = client.post("/admin/login", data={"password": "test-admin-password"})
    assert response.headers["Location"].endswith("/admin/products")


def test_admin_logout_clears_admin_session(admin_client):
    admin_client.get("/admin/logout")
    with admin_client.session_transaction() as sess:
        assert "is_admin" not in sess


# ---------------------------------------------------------------------------
