"""UI: storefront home page, navigation and the product grid."""
import pytest

from tests.utils.data_helpers import PRODUCTS, WATCH, money, make_item, make_order


@pytest.mark.smoke
class TestHomePage:
    def test_page_title_and_site_name(self, home_page):
        home_page.open()
        assert home_page.driver.title == "Afeef'z Store"
        assert home_page.site_title() == "Afeef'z Store"

    def test_all_products_are_listed(self, home_page):
        home_page.open()
        assert sorted(home_page.product_names()) == sorted(p["name"] for p in PRODUCTS.values())

    def test_product_card_shows_brand_description_and_price(self, home_page):
        home_page.open()
        card = home_page.card(WATCH["name"])
        assert card.brand == WATCH["brand"]
        assert card.description == WATCH["description"]
        assert card.price == WATCH["price"]

    def test_prices_use_rupee_formatting(self, home_page):
        home_page.open()
        price_text = home_page.driver.find_element(*home_page.PRODUCT_CARDS).text
        assert "\u20b9" in price_text and money(WATCH["price"]) in home_page.driver.page_source

    def test_empty_cart_message_is_shown_initially(self, home_page):
        home_page.open()
        assert home_page.cart.is_empty()
        assert not home_page.cart.checkout_button_visible()

    def test_unrated_products_show_no_rating(self, home_page):
        home_page.open()
        assert all(card.rating_text == "" for card in home_page.cards())

    def test_rated_product_shows_average_rating(self, home_page, seed_orders):
        seed_orders(make_order([make_item(WATCH)], rating=5, feedback="great", status="delivered"))
        home_page.open()
        assert home_page.card(WATCH["name"]).rating_text == "5.0 / 5"


@pytest.mark.smoke
class TestNavigation:
    def test_support_link(self, home_page):
        support = home_page.open().go_to_support()
        assert support.current_path == "/support"
        assert support.heading() == "AI Support Assistant"

    def test_login_link_is_shown_to_guests(self, home_page):
        home_page.open()
        assert home_page.is_present(home_page.NAV_LOGIN)
        assert not home_page.is_present(home_page.NAV_LOGOUT)
        assert not home_page.is_present(home_page.NAV_MY_ORDERS)

    def test_login_link_opens_login_form(self, home_page):
        login = home_page.open().go_to_login()
        assert login.current_path == "/login"
        assert login.heading() == "Login with Phone Number"

    def test_admin_link_asks_guests_to_sign_in(self, home_page):
        home_page.open().go_to_admin()
        assert home_page.current_path == "/admin/login"
        assert "Please sign in as admin to access that page." in home_page.flash_messages()

    def test_clicking_a_product_opens_its_detail_page(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])
        assert detail.current_path == f"/product/{WATCH['id']}"
        assert detail.name() == WATCH["name"]

    def test_store_link_returns_to_home(self, home_page):
        support = home_page.open().go_to_support()
        store = support.go_to_store()
        assert store.current_path == "/"
        assert len(store.cards()) == len(PRODUCTS)
