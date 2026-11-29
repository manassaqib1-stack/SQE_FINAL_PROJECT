"""UI: customer login with country calling code + phone number."""
import pytest

from tests.utils.data_helpers import DEFAULT_COUNTRY, DEFAULT_PHONE, HOODIE


class TestSuccessfulLogin:
    @pytest.mark.smoke
    def test_valid_login_shows_welcome_message_and_nav_changes(self, login_page):
        home = login_page.open().login("India (+91)", "9849008172")
        assert home.current_path == "/"
        assert "Logged in successfully." in home.flash_messages()
        assert home.logged_in_label() == "Logged in: +91 9849008172"
        assert home.is_present(home.NAV_MY_ORDERS) and home.is_present(home.NAV_LOGOUT)
        assert not home.is_present(home.NAV_LOGIN)

    def test_country_dropdown_lists_calling_codes_from_the_catalogue(self, login_page):
        login_page.open()
        assert login_page.country_options() == ["Select country...", "India (+91)", "Pakistan (+92)", "United States (+1)"]

    def test_other_country_code_is_displayed(self, login_page):
        home = login_page.open().login("Pakistan (+92)", "3001234567")
        assert home.logged_in_label() == "Logged in: +92 3001234567"

    @pytest.mark.parametrize("phone", ["123456", "1234567890123456"])
    def test_phone_length_boundaries_are_accepted(self, login_page, phone):
        home = login_page.open().login(DEFAULT_COUNTRY, phone)
        assert home.logged_in_label().endswith(phone)

    def test_logout_returns_to_guest_state(self, customer_home):
        home = customer_home.logout()
        assert "Logged out." in home.flash_messages()
        assert not home.is_logged_in()
        assert home.is_present(home.NAV_LOGIN)


class TestInvalidInputIsBlockedByTheBrowser:
    """HTML5 validation stops these submissions before they ever reach the server."""

    def test_empty_phone_is_blocked(self, login_page):
        login_page.open().select_country(DEFAULT_COUNTRY).submit_expecting_block()
        assert login_page.phone_validity()["valueMissing"]
        assert login_page.current_path == "/login"
        assert not login_page.has_flash()

    @pytest.mark.parametrize("phone", ["12345", "abc123", "98-4900-8172", "98 490 08172", "+919849008172"])
    def test_malformed_phone_numbers_are_blocked(self, login_page, phone):
        login_page.open().select_country(DEFAULT_COUNTRY).enter_phone(phone).submit_expecting_block()
        assert login_page.phone_validity()["patternMismatch"]
        assert login_page.current_path == "/login"
        assert not login_page.is_logged_in()

    def test_missing_country_is_blocked(self, login_page):
        login_page.open().enter_phone(DEFAULT_PHONE).submit_expecting_block()
        assert login_page.country_validity()["valueMissing"]
        assert login_page.current_path == "/login"

    def test_valid_input_passes_browser_validation(self, login_page):
        login_page.open().select_country(DEFAULT_COUNTRY).enter_phone("123456")
        assert login_page.phone_validity()["valid"] and login_page.country_validity()["valid"]


class TestLoginRedirects:
    def test_my_orders_requires_login(self, login_page):
        from tests.pages.my_orders_page import MyOrdersPage

        MyOrdersPage(login_page.driver, login_page.base_url).open()
        assert login_page.current_path == "/login"
        assert "Please login to view your orders." in login_page.flash_messages()

    def test_my_orders_login_then_returns_to_my_orders(self, login_page):
        from tests.pages.my_orders_page import MyOrdersPage

        MyOrdersPage(login_page.driver, login_page.base_url).open()
        orders = login_page.login(DEFAULT_COUNTRY, DEFAULT_PHONE)
        assert orders.current_path == "/my-orders"
        assert orders.empty_message_visible()

    def test_checkout_login_then_returns_to_checkout(self, home_page):
        home_page.open().add_to_cart(HOODIE["name"])
        login = home_page.cart.checkout()
        assert login.current_path == "/login"
        assert "Please login with your phone number before checking out." in login.flash_messages()
        checkout = login.login(DEFAULT_COUNTRY, DEFAULT_PHONE)
        assert checkout.current_path == "/checkout"

    def test_login_survives_cart_changes(self, customer_home):
        customer_home.add_to_cart(HOODIE["name"])
        assert customer_home.is_logged_in()
