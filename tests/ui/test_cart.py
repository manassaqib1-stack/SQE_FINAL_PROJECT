"""UI: shopping cart behaviour in the sidebar."""
import pytest

from tests.utils.data_helpers import BACKPACK, HOODIE, WATCH


@pytest.mark.smoke
def test_adding_a_product_shows_flash_and_cart_line(home_page):
    home_page.open().add_to_cart(WATCH["name"])
    assert f"Added {WATCH['name']} to cart." in home_page.flash_messages()
    assert home_page.cart.names() == [WATCH["name"]]
    assert home_page.cart.quantity_of(WATCH["name"]) == 1
    assert home_page.cart.total() == WATCH["price"]
    assert home_page.cart.checkout_button_visible()


def test_cart_line_shows_unit_price(home_page):
    home_page.open().add_to_cart(BACKPACK["name"])
    assert home_page.cart.lines()[0].unit_price == BACKPACK["price"]


def test_adding_the_same_product_twice_increases_quantity(home_page):
    home_page.open().add_to_cart(WATCH["name"]).add_to_cart(WATCH["name"])
    assert home_page.cart.lines()[0].quantity == 2
    assert home_page.cart.total() == pytest.approx(2 * WATCH["price"])


def test_total_sums_different_products(home_page):
    home_page.open().add_to_cart(WATCH["name"]).add_to_cart(HOODIE["name"]).add_to_cart(BACKPACK["name"])
    assert sorted(home_page.cart.names()) == sorted([WATCH["name"], HOODIE["name"], BACKPACK["name"]])
    assert home_page.cart.total() == pytest.approx(WATCH["price"] + HOODIE["price"] + BACKPACK["price"])


def test_plus_link_increases_quantity_and_total(home_page):
    home_page.open().add_to_cart(HOODIE["name"])
    home_page.cart.increase(HOODIE["name"])
    home_page.cart.increase(HOODIE["name"])
    assert home_page.cart.quantity_of(HOODIE["name"]) == 3
    assert home_page.cart.total() == pytest.approx(3 * HOODIE["price"])


def test_minus_link_decreases_quantity(home_page):
    home_page.open().add_to_cart(HOODIE["name"])
    home_page.cart.increase(HOODIE["name"])
    home_page.cart.decrease(HOODIE["name"])
    assert home_page.cart.quantity_of(HOODIE["name"]) == 1
    assert home_page.cart.total() == pytest.approx(HOODIE["price"])


def test_minus_on_quantity_one_removes_the_item(home_page):
    home_page.open().add_to_cart(HOODIE["name"])
    home_page.cart.decrease(HOODIE["name"])
    assert home_page.cart.is_empty()
    assert not home_page.cart.checkout_button_visible()


def test_remove_link_deletes_the_whole_line(home_page):
    home_page.open().add_to_cart(HOODIE["name"]).add_to_cart(HOODIE["name"]).add_to_cart(WATCH["name"])
    home_page.cart.remove(HOODIE["name"])
    assert home_page.cart.names() == [WATCH["name"]]
    assert home_page.cart.total() == pytest.approx(WATCH["price"])


def test_removing_the_last_item_empties_the_cart(home_page):
    home_page.open().add_to_cart(WATCH["name"])
    home_page.cart.remove(WATCH["name"])
    assert home_page.cart.is_empty()
    assert home_page.cart.total() == 0.0


def test_cart_survives_navigation_and_reload(home_page):
    home_page.open().add_to_cart(WATCH["name"])
    home_page.open_product(BACKPACK["name"])
    home_page.open()
    assert home_page.cart.names() == [WATCH["name"]]


def test_cart_is_kept_in_the_session_cookie(home_page, driver):
    """Deleting cookies (a brand-new visitor) gives an empty cart."""
    home_page.open().add_to_cart(WATCH["name"])
    driver.delete_all_cookies()
    home_page.open()
    assert home_page.cart.is_empty()
