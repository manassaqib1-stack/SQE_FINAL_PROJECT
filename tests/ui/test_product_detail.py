"""UI: product detail page - information, reviews, carousel and related products."""
import pytest

from tests.utils.data_helpers import BACKPACK, HEADPHONES, HOODIE, LAMP, PRODUCTS, WATCH, make_item, make_order


class TestProductInformation:
    @pytest.mark.smoke
    def test_shows_name_brand_price_and_description(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])
        assert detail.name() == WATCH["name"]
        assert detail.brand() == f"Brand: {WATCH['brand']}"
        assert detail.price() == WATCH["price"]
        assert detail.description() == WATCH["description"]

    def test_unknown_product_redirects_home_with_error(self, home_page):
        from tests.pages.product_detail_page import ProductDetailPage

        ProductDetailPage(home_page.driver, home_page.base_url, "does-not-exist").open()
        assert home_page.current_path == "/"
        assert "Product not found." in home_page.flash_messages()

    def test_back_to_products_link(self, home_page):
        detail = home_page.open().open_product(LAMP["name"])
        assert detail.back_to_products().current_path == "/"

    def test_similar_products_are_suggested_and_clickable(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])
        names = detail.similar_product_names()
        assert names and WATCH["name"] not in names
        target = names[0]
        assert detail.open_similar_product(target).name() == target


class TestReviews:
    def test_product_without_reviews_shows_placeholder_summary(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])
        assert detail.review_summary().startswith("No review summary yet")
        assert not detail.has_reviews_section()

    def test_reviews_ratings_and_summary_are_displayed(self, home_page, seed_orders):
        seed_orders(
            make_order([make_item(WATCH)], rating=5, feedback="Great comfort, love the color", name="Sara", status="delivered"),
            make_order([make_item(WATCH)], rating=3, feedback="Delivery was slow", name="Omar", status="delivered"),
        )
        detail = home_page.open().open_product(WATCH["name"])
        section = detail.reviews_section_text()
        assert "4.0" in section and "2 customers ratings" in section
        assert detail.review_texts() == ["Great comfort, love the color", "Delivery was slow"]
        assert detail.review_authors() == ["Sara", "Omar"]
        summary = detail.review_summary()
        assert summary.startswith("Pros:") and "comfort" in summary and "delivery speed" in summary

    def test_singular_wording_for_one_rating(self, home_page, seed_orders):
        seed_orders(make_order([make_item(WATCH)], rating=4, feedback="Solid", status="delivered"))
        detail = home_page.open().open_product(WATCH["name"])
        assert "1 customer rating" in detail.reviews_section_text()

    def test_reviews_of_other_products_are_not_shown(self, home_page, seed_orders):
        seed_orders(make_order([make_item(BACKPACK)], rating=5, feedback="Roomy bag", status="delivered"))
        detail = home_page.open().open_product(WATCH["name"])
        assert detail.review_texts() == []

    def test_customers_also_liked_appears_for_frequent_co_purchases(self, home_page, seed_orders, driver):
        seed_orders(make_order([make_item(WATCH), make_item(HEADPHONES)]))
        detail = home_page.open().open_product(WATCH["name"])
        assert HEADPHONES["name"] in driver.find_element("tag name", "main").text
        assert detail.is_present(("xpath", "//h3[normalize-space()='Customers also liked']"))


class TestCarousel:
    def test_next_and_previous_cycle_through_images(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])  # primary image + 1 extra
        first = detail.carousel_image_src()
        detail.next_image()
        second = detail.carousel_image_src()
        assert second != first
        detail.previous_image()
        assert detail.carousel_image_src() == first

    def test_carousel_wraps_around(self, home_page):
        detail = home_page.open().open_product(WATCH["name"])
        first = detail.carousel_image_src()
        detail.next_image()
        detail.next_image()  # only two images -> back to the first
        assert detail.carousel_image_src() == first


class TestAddToCartFromDetail:
    def test_adds_product_and_returns_to_store(self, home_page):
        detail = home_page.open().open_product(HOODIE["name"])
        home = detail.add_to_cart()
        assert home.current_path == "/"
        assert home.cart.names() == [HOODIE["name"]]
        assert home.cart.total() == HOODIE["price"]

    def test_cart_sidebar_is_also_visible_on_detail_pages(self, home_page):
        home_page.open().add_to_cart(HOODIE["name"])
        detail = home_page.open_product(WATCH["name"])
        assert detail.cart.names() == [HOODIE["name"]]
        assert detail.cart.total() == HOODIE["price"]
