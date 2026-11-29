"""UI: complete user journeys that cross customer and admin areas."""
import pytest

from tests.pages.admin_login_page import AdminLoginPage
from tests.pages.admin_orders_page import AdminOrdersPage
from tests.pages.home_page import HomePage
from tests.pages.login_page import LoginPage
from tests.utils.data_helpers import (
    BACKPACK, DEFAULT_ADDRESS, DEFAULT_COUNTRY, DEFAULT_PHONE, HOODIE, WATCH,
)


@pytest.mark.e2e
@pytest.mark.smoke
def test_purchase_fulfilment_and_review_journey(driver, base_url, admin_password):
    """Customer buys -> admin ships and delivers -> customer reviews -> review is public."""
    # 1. A guest browses, searches and fills the cart
    store = HomePage(driver, base_url).open()
    store.search("watch")
    assert store.product_names() == [WATCH["name"]]
    store.add_to_cart(WATCH["name"]).add_to_cart(WATCH["name"])
    store.clear_search().add_to_cart(HOODIE["name"])
    assert store.cart.total() == pytest.approx(2 * WATCH["price"] + HOODIE["price"])

    # 2. Checkout forces a login, then returns to checkout
    login = store.cart.checkout()
    checkout = login.login(DEFAULT_COUNTRY, DEFAULT_PHONE)
    assert checkout.current_path == "/checkout"

    # 3. The customer places the order
    confirmation = checkout.place_order(DEFAULT_ADDRESS)
    order_id = confirmation.order_id()
    my_orders = confirmation.go_to_my_orders()
    assert my_orders.status_of(order_id) == "pending"
    assert not my_orders.has_feedback_form(order_id)

    # 4. The admin sees the new order and moves it through fulfilment
    admin_login = AdminLoginPage(driver, base_url).open()
    admin_login.sign_in(admin_password)
    orders = AdminOrdersPage(driver, base_url).open()
    row = orders.row(order_id)
    assert row.is_new and row.status == "pending" and row.phone == DEFAULT_PHONE
    orders.view(order_id).edit().set_status("shipped").save()
    detail = AdminOrdersPage(driver, base_url).open().edit(order_id).set_status("delivered").save()
    assert detail.status() == "delivered"

    # 5. The customer (still logged in) sees the new status and leaves a review
    my_orders = HomePage(driver, base_url).open().go_to_my_orders()
    assert my_orders.status_of(order_id) == "delivered"
    assert my_orders.has_feedback_form(order_id)
    my_orders.submit_feedback(order_id, 5, "Great quality and fast delivery")
    assert "Thank you for your feedback." in my_orders.flash_messages()

    # 6. The review is now public on the product page and in the store grid
    store = HomePage(driver, base_url).open()
    assert store.card(WATCH["name"]).rating_text == "5.0 / 5"
    detail_page = store.open_product(WATCH["name"])
    assert detail_page.review_texts() == ["Great quality and fast delivery"]
    assert "1 customer rating" in detail_page.reviews_section_text()
    assert "overall quality" in detail_page.review_summary()


@pytest.mark.e2e
def test_admin_adds_product_customer_buys_it(driver, base_url, admin_password):
    from tests.pages.admin_product_form_page import AddProductPage

    AdminLoginPage(driver, base_url).open().sign_in(admin_password)
    AddProductPage(driver, base_url).open().fill(
        name="Breeze Desk Fan", brand="Breeze", price="19.50", description="Quiet fan", image_url="https://img.invalid/fan.png"
    ).submit()

    store = HomePage(driver, base_url).open().search("fan")
    store.add_to_cart("Breeze Desk Fan")
    login = store.cart.checkout()
    confirmation = login.login(DEFAULT_COUNTRY, DEFAULT_PHONE).place_order(DEFAULT_ADDRESS)
    assert confirmation.total() == pytest.approx(19.5)
    assert confirmation.items() == ["1 \u00d7 Breeze Desk Fan \u2014 \u20b919.50"]


@pytest.mark.e2e
def test_admin_price_change_is_reflected_in_the_cart_total(driver, base_url, admin_password):
    from tests.pages.admin_products_page import AdminProductsPage

    store = HomePage(driver, base_url).open().add_to_cart(BACKPACK["name"])
    assert store.cart.total() == BACKPACK["price"]
    AdminLoginPage(driver, base_url).open().sign_in(admin_password)
    AdminProductsPage(driver, base_url).open().edit(BACKPACK["name"]).fill(price="100").submit()
    store = HomePage(driver, base_url).open()
    assert store.cart.total() == 100.0  # the cart stores ids and quantities, so prices stay live
