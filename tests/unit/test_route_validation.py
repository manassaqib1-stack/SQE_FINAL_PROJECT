"""Route-level tests using Flask's test client (no browser).

These cover server-side validation that a browser can never reach because HTML5
validation blocks the request first - exactly the cases Selenium cannot exercise.
"""
import pytest

from tests.utils.data_helpers import DEFAULT_ADDRESS, DEFAULT_PHONE, HEADPHONES, WATCH, make_order, read_json


@pytest.fixture
def client(shop):
    with shop.app.test_client() as test_client:
        yield test_client


def post_follow(client, url, **data):
    return client.post(url, data=data, follow_redirects=True)


def sign_in(client, phone=DEFAULT_PHONE, country="+91"):
    return post_follow(client, "/login", phone=phone, country_code=country)


def sign_in_admin(client, admin_password):
    return post_follow(client, "/admin/login", password=admin_password)


def session_of(client):
    with client.session_transaction() as sess:
        return dict(sess)


# ----------------------------------------------------------------- customer login
class TestCustomerLoginValidation:
    def test_empty_phone_is_rejected(self, client):
        response = post_follow(client, "/login", phone="", country_code="+91")
        assert b"Phone number is required." in response.data
        assert "phone" not in session_of(client)

    @pytest.mark.parametrize("phone", ["abc", "12345", "1-2-3-4-5", "   "])
    def test_phone_with_fewer_than_six_digits_is_rejected(self, client, phone):
        response = post_follow(client, "/login", phone=phone, country_code="+91")
        assert b"Please enter a valid phone number." in response.data or b"Phone number is required." in response.data
        assert "phone" not in session_of(client)

    def test_six_digits_is_the_minimum_accepted(self, client):
        response = sign_in(client, phone="123456")
        assert b"Logged in successfully." in response.data
        assert session_of(client)["phone"] == "123456"

    def test_phone_is_stripped_to_digits(self, client):
        sign_in(client, phone="98-490 08172")
        assert session_of(client)["phone"] == "9849008172"

    def test_country_code_is_remembered(self, client):
        sign_in(client, country="+92")
        assert session_of(client)["country_code"] == "+92"

    def test_logout_clears_the_phone(self, client):
        sign_in(client)
        response = client.get("/logout", follow_redirects=True)
        assert b"Logged out." in response.data
        assert "phone" not in session_of(client)

    def test_login_page_lists_all_calling_codes(self, client):
        page = client.get("/login").data
        assert b"India (+91)" in page and b"Pakistan (+92)" in page


# ------------------------------------------------------------------------ cart
class TestCartRoutes:
    def test_adding_unknown_product_shows_error(self, client):
        response = client.get("/cart/add/ghost", follow_redirects=True)
        assert b"Product not found." in response.data
        assert session_of(client).get("cart", {}) == {}

    def test_adding_same_product_twice_increments_quantity(self, client):
        client.get("/cart/add/p-watch")
        client.get("/cart/add/p-watch")
        assert session_of(client)["cart"] == {"p-watch": 2}

    def test_decrease_to_zero_removes_the_line(self, client):
        client.get("/cart/add/p-watch")
        client.get("/cart/decrease/p-watch")
        assert "p-watch" not in session_of(client)["cart"]

    def test_decrease_on_missing_line_is_harmless(self, client):
        assert client.get("/cart/decrease/p-watch").status_code == 302

    def test_remove_deletes_whole_line(self, client):
        for _ in range(3):
            client.get("/cart/add/p-watch")
        client.get("/cart/remove/p-watch")
        assert session_of(client)["cart"] == {}

    def test_increase_unknown_product_shows_error(self, client):
        assert b"Product not found." in client.get("/cart/increase/ghost", follow_redirects=True).data


# -------------------------------------------------------------------- checkout
class TestCheckoutRules:
    def test_checkout_requires_login(self, client):
        client.get("/cart/add/p-watch")
        response = client.get("/checkout", follow_redirects=True)
        assert b"Please login with your phone number before checking out." in response.data

    def test_checkout_with_empty_cart_redirects_home(self, client):
        sign_in(client)
        assert b"Your cart is empty." in client.get("/checkout", follow_redirects=True).data

    def test_blank_address_is_rejected_and_no_order_is_saved(self, client, stored_orders):
        sign_in(client)
        client.get("/cart/add/p-watch")
        response = post_follow(client, "/checkout", address="   ")
        assert b"Please enter a delivery address." in response.data
        assert stored_orders() == []

    def test_valid_order_is_saved_and_cart_cleared(self, client, stored_orders):
        sign_in(client)
        client.get("/cart/add/p-watch")
        client.get("/cart/add/p-watch")
        client.get(f"/cart/add/{HEADPHONES['id']}")
        response = post_follow(client, "/checkout", address=DEFAULT_ADDRESS)
        assert b"Thank you for your purchase!" in response.data
        (order,) = stored_orders()
        assert order["phone"] == DEFAULT_PHONE
        assert order["status"] == "pending"
        assert order["address"] == DEFAULT_ADDRESS
        assert order["total"] == pytest.approx(2 * WATCH["price"] + HEADPHONES["price"])
        assert {i["id"]: i["quantity"] for i in order["items"]} == {"p-watch": 2, "p-headphones": 1}
        assert "cart" not in session_of(client)

    def test_confirmation_page_for_unknown_order_redirects_home(self, client):
        assert b"Order not found." in client.get("/order/does-not-exist", follow_redirects=True).data

    @pytest.mark.known_defect
    @pytest.mark.xfail(reason="DEFECT: the 10-character minimum is enforced only in the browser; the server accepts any non-empty address")
    def test_server_rejects_address_shorter_than_ten_characters(self, client, stored_orders):
        sign_in(client)
        client.get("/cart/add/p-watch")
        post_follow(client, "/checkout", address="abc")
        assert stored_orders() == []


# --------------------------------------------------------------------- feedback
class TestOrderFeedback:
    def test_feedback_requires_login(self, client, seed_orders):
        order = seed_orders(make_order(status="delivered"))[0]
        response = post_follow(client, f"/order/{order['id']}/feedback", rating="5", feedback="hi")
        assert b"Please login to submit feedback." in response.data

    def test_owner_can_leave_feedback(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order(status="delivered"))[0]
        sign_in(client)
        response = post_follow(client, f"/order/{order['id']}/feedback", rating="4", feedback="Nice")
        assert b"Thank you for your feedback." in response.data
        assert stored_orders()[0]["rating"] == 4 and stored_orders()[0]["feedback"] == "Nice"

    def test_other_customer_is_denied(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order(phone="111111", status="delivered"))[0]
        sign_in(client, phone="222222")
        response = post_follow(client, f"/order/{order['id']}/feedback", rating="1", feedback="hacked")
        assert b"Order not found or access denied." in response.data
        assert "rating" not in stored_orders()[0]

    def test_non_numeric_rating_is_stored_as_none(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order(status="delivered"))[0]
        sign_in(client)
        post_follow(client, f"/order/{order['id']}/feedback", rating="abc", feedback="text only")
        assert stored_orders()[0]["rating"] is None

    def test_unknown_order_is_denied(self, client):
        sign_in(client)
        assert b"Order not found or access denied." in post_follow(client, "/order/nope/feedback", rating="5").data

    @pytest.mark.known_defect
    @pytest.mark.xfail(reason="DEFECT: the UI hides the feedback form until delivery, but the server accepts feedback for any status")
    def test_feedback_is_refused_for_undelivered_orders(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order(status="pending"))[0]
        sign_in(client)
        post_follow(client, f"/order/{order['id']}/feedback", rating="5", feedback="premature")
        assert "rating" not in stored_orders()[0]


# ------------------------------------------------------------------ admin access
class TestAdminAccessControl:
    @pytest.mark.parametrize(
        "url", ["/admin", "/admin/products", "/admin/add", "/admin/orders", "/admin/brands", "/admin/codes"]
    )
    def test_admin_pages_redirect_anonymous_visitors_to_login(self, client, url):
        response = client.get(url)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/admin/login")

    @pytest.mark.parametrize("url", ["/admin/delete/p-watch", "/admin/orders/x", "/admin/codes/delete"])
    def test_admin_post_endpoints_are_protected(self, client, url, stored_products):
        client.post(url)
        assert len(stored_products()) == 6

    def test_wrong_password_is_rejected(self, client):
        response = post_follow(client, "/admin/login", password="wrong")
        assert b"Invalid admin password." in response.data
        assert "is_admin" not in session_of(client)

    def test_correct_password_signs_in(self, client, admin_password):
        assert b"Admin signed in." in sign_in_admin(client, admin_password).data

    def test_password_check_is_case_sensitive(self, client, admin_password):
        post_follow(client, "/admin/login", password=admin_password.lower())
        assert "is_admin" not in session_of(client)

    def test_admin_logout(self, client, admin_password):
        sign_in_admin(client, admin_password)
        assert b"Admin signed out." in client.get("/admin/logout", follow_redirects=True).data
        assert client.get("/admin").status_code == 302

    def test_customer_login_does_not_grant_admin_rights(self, client):
        sign_in(client)
        assert client.get("/admin").status_code == 302


# --------------------------------------------------------------- admin products
class TestAdminProductValidation:
    @pytest.fixture(autouse=True)
    def _admin(self, client, admin_password):
        sign_in_admin(client, admin_password)

    def test_missing_brand_is_rejected(self, client, stored_products):
        response = post_follow(client, "/admin/add", name="Desk Fan", brand="", price="20")
        assert b"Name, brand, and price are required." in response.data
        assert len(stored_products()) == 6

    def test_non_numeric_price_is_rejected(self, client, stored_products):
        response = post_follow(client, "/admin/add", name="Desk Fan", brand="Breeze", price="abc")
        assert b"Price must be a valid number." in response.data
        assert len(stored_products()) == 6

    def test_valid_product_is_inserted_first(self, client, stored_products):
        response = post_follow(client, "/admin/add", name="Desk Fan", brand="Breeze", price="19.5", description="Quiet fan", image_url="https://x.invalid/a.png")
        assert b"Product added successfully." in response.data
        newest = stored_products()[0]
        assert (newest["name"], newest["brand"], newest["price"]) == ("Desk Fan", "Breeze", 19.5)

    def test_edit_updates_all_fields(self, client, stored_products):
        post_follow(client, "/admin/edit/p-lamp", name="Luma Lamp 2", brand="Luma", price="60", description="New", image_url="")
        lamp = next(p for p in stored_products() if p["id"] == "p-lamp")
        assert (lamp["name"], lamp["brand"], lamp["price"]) == ("Luma Lamp 2", "Luma", 60.0)

    def test_edit_unknown_product_redirects_with_error(self, client):
        assert b"Product not found." in client.get("/admin/edit/ghost", follow_redirects=True).data

    def test_delete_product(self, client, stored_products):
        response = post_follow(client, "/admin/delete/p-lamp")
        assert b"Product deleted." in response.data
        assert "p-lamp" not in [p["id"] for p in stored_products()]

    def test_delete_unknown_product(self, client, stored_products):
        assert b"Product not found." in post_follow(client, "/admin/delete/ghost").data
        assert len(stored_products()) == 6

    def test_blank_brand_update_is_rejected(self, client):
        assert b"Brand is required." in post_follow(client, "/admin/brands/update/p-lamp", brand="  ").data


# ----------------------------------------------------------------- admin orders
class TestAdminOrderRules:
    @pytest.fixture(autouse=True)
    def _admin(self, client, admin_password):
        sign_in_admin(client, admin_password)

    def test_viewing_an_order_marks_it_as_seen(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order())[0]
        client.get(f"/admin/order/{order['id']}")
        assert stored_orders()[0]["seen"] is True

    def test_status_update(self, client, seed_orders, stored_orders):
        order = seed_orders(make_order())[0]
        post_follow(client, f"/admin/order/{order['id']}/status", status="shipped")
        assert stored_orders()[0]["status"] == "shipped"

    def test_status_update_requires_a_status(self, client, seed_orders):
        order = seed_orders(make_order())[0]
        assert b"Status is required." in post_follow(client, f"/admin/order/{order['id']}/status").data

    def test_edit_requires_a_phone(self, client, seed_orders):
        order = seed_orders(make_order())[0]
        assert b"Phone is required." in post_follow(client, f"/admin/order/{order['id']}/edit", phone="", address="x", status="pending").data

    def test_delete_order(self, client, seed_orders, stored_orders):
        keep, drop = seed_orders(make_order(), make_order())
        assert b"Order removed." in post_follow(client, f"/admin/order/{drop['id']}/delete").data
        assert [o["id"] for o in stored_orders()] == [keep["id"]]

    def test_unknown_order_redirects_to_list(self, client):
        assert b"Order not found." in client.get("/admin/order/ghost", follow_redirects=True).data


# ----------------------------------------------------------------- calling codes
class TestAdminCallingCodes:
    @pytest.fixture(autouse=True)
    def _admin(self, client, admin_password):
        sign_in_admin(client, admin_password)

    def test_add_code(self, client, shop):
        assert b"Calling code added." in post_follow(client, "/admin/codes/add", code="+44", name="United Kingdom").data
        assert read_json(shop.CALLING_CODES_PATH)[0] == {"code": "+44", "name": "United Kingdom"}

    def test_duplicate_code_is_rejected(self, client, shop):
        assert b"This calling code already exists." in post_follow(client, "/admin/codes/add", code="+91", name="Again").data
        assert len(read_json(shop.CALLING_CODES_PATH)) == 3

    @pytest.mark.parametrize("data", [{"code": "", "name": "X"}, {"code": "+1", "name": ""}])
    def test_both_fields_are_required(self, client, data):
        assert b"Code and name are required." in post_follow(client, "/admin/codes/add", **data).data

    def test_delete_code(self, client, shop):
        post_follow(client, "/admin/codes/delete", code="+92")
        assert "+92" not in [c["code"] for c in read_json(shop.CALLING_CODES_PATH)]
