"""UI: checkout form, validation, order confirmation."""
import pytest

from tests.utils.data_helpers import BACKPACK, DEFAULT_ADDRESS, DEFAULT_PHONE, HOODIE, WATCH, money

JS_ALERT_TEXT = "Please enter a complete delivery address (at least 10 characters)"


@pytest.fixture
def checkout_page(customer_home):
    """Logged-in customer with 2 x Aurora Smartwatch + 1 x CloudLite Backpack on the checkout page."""
    customer_home.add_to_cart(WATCH["name"]).add_to_cart(WATCH["name"]).add_to_cart(BACKPACK["name"])
    return customer_home.cart.checkout()


class TestOrderSummary:
    @pytest.mark.smoke
    def test_summary_lists_items_quantities_and_totals(self, checkout_page):
        expected_total = 2 * WATCH["price"] + BACKPACK["price"]
        summary = checkout_page.summary_text()
        assert WATCH["name"] in summary and BACKPACK["name"] in summary
        assert f"2 \u00d7 {money(WATCH['price'])}" in summary
        assert checkout_page.grand_total() == pytest.approx(expected_total)
        assert f"Place Order ({money(expected_total)})" == checkout_page.place_order_button_text()

    def test_address_preview_updates_while_typing(self, checkout_page):
        assert checkout_page.address_preview() == "Enter address above"
        checkout_page.enter_address("221B Baker Street")
        checkout_page.wait_for_address_preview("221B Baker Street")

    def test_continue_shopping_returns_to_store_with_cart_intact(self, checkout_page):
        home = checkout_page.continue_shopping()
        assert home.current_path == "/"
        assert home.cart.quantity_of(WATCH["name"]) == 2


class TestAddressValidation:
    def test_empty_address_is_blocked(self, checkout_page):
        checkout_page.try_place_order()
        assert checkout_page.address_validity()["valueMissing"]
        assert checkout_page.current_path == "/checkout"

    @pytest.mark.parametrize("address", ["1", "12 Main S", "123456789"])
    def test_address_shorter_than_ten_characters_is_blocked(self, checkout_page, address):
        checkout_page.enter_address(address).try_place_order()
        assert checkout_page.address_validity()["tooShort"]
        assert checkout_page.current_path == "/checkout"

    def test_ten_blank_spaces_are_caught_by_the_page_script(self, checkout_page):
        checkout_page.enter_address(" " * 10).try_place_order()
        assert checkout_page.accept_alert() == JS_ALERT_TEXT
        assert checkout_page.current_path == "/checkout"

    def test_exactly_ten_characters_is_accepted(self, checkout_page):
        address = "12 Main St"
        assert len(address) == 10
        confirmation = checkout_page.place_order(address)
        assert confirmation.delivery_address() == address


class TestPlacingAnOrder:
    @pytest.mark.smoke
    def test_successful_order_shows_confirmation(self, checkout_page, stored_orders):
        total = 2 * WATCH["price"] + BACKPACK["price"]
        confirmation = checkout_page.place_order(DEFAULT_ADDRESS)
        assert "Thank you for your purchase! Your order has been placed." in confirmation.flash_messages()
        assert confirmation.heading() == "Order Confirmation"
        assert confirmation.phone() == DEFAULT_PHONE
        assert confirmation.delivery_address() == DEFAULT_ADDRESS
        assert confirmation.total() == pytest.approx(total)
        assert sorted(confirmation.items()) == sorted(
            [f"2 \u00d7 {WATCH['name']} \u2014 {money(2 * WATCH['price'])}", f"1 \u00d7 {BACKPACK['name']} \u2014 {money(BACKPACK['price'])}"]
        )
        (saved,) = stored_orders()
        assert saved["id"] == confirmation.order_id()

    def test_cart_is_emptied_after_ordering(self, checkout_page):
        confirmation = checkout_page.place_order(DEFAULT_ADDRESS)
        home = confirmation.go_to_store()
        assert home.cart.is_empty()

    def test_order_appears_in_my_orders_as_pending(self, checkout_page):
        confirmation = checkout_page.place_order(DEFAULT_ADDRESS)
        order_id = confirmation.order_id()
        my_orders = confirmation.go_to_my_orders()
        assert my_orders.order_ids() == [order_id]
        assert my_orders.status_of(order_id) == "pending"
        assert my_orders.total_of(order_id) == pytest.approx(2 * WATCH["price"] + BACKPACK["price"])

    def test_address_is_prefilled_for_the_next_order(self, checkout_page):
        confirmation = checkout_page.place_order(DEFAULT_ADDRESS)
        home = confirmation.go_to_store().add_to_cart(HOODIE["name"])
        second_checkout = home.cart.checkout()
        assert second_checkout.address_value() == DEFAULT_ADDRESS

    def test_two_orders_get_different_ids(self, checkout_page):
        first = checkout_page.place_order(DEFAULT_ADDRESS)
        first_id = first.order_id()
        home = first.go_to_store().add_to_cart(HOODIE["name"])
        second = home.cart.checkout().place_order()
        assert second.order_id() != first_id
