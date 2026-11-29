"""Unit tests: cart maths and small validation helpers."""
import pytest

from tests.utils.data_helpers import BACKPACK, HOODIE, WATCH, make_order


class TestCalculateCartItems:
    PRODUCTS = [WATCH, BACKPACK, HOODIE]

    def test_empty_cart(self, shop):
        assert shop.calculate_cart_items({}, self.PRODUCTS) == ([], 0.0)

    def test_single_item(self, shop):
        items, total = shop.calculate_cart_items({WATCH["id"]: 1}, self.PRODUCTS)
        assert total == pytest.approx(129.99)
        assert items == [
            {"id": "p-watch", "name": "Aurora Smartwatch", "price": 129.99, "quantity": 1, "total": pytest.approx(129.99)}
        ]

    def test_quantity_multiplies_price(self, shop):
        _, total = shop.calculate_cart_items({HOODIE["id"]: 3}, self.PRODUCTS)
        assert total == pytest.approx(149.97)

    def test_multiple_products_are_summed(self, shop):
        items, total = shop.calculate_cart_items({WATCH["id"]: 1, BACKPACK["id"]: 2}, self.PRODUCTS)
        assert len(items) == 2
        assert total == pytest.approx(129.99 + 2 * 74.5)

    def test_unknown_product_is_skipped(self, shop):
        items, total = shop.calculate_cart_items({"ghost": 5, WATCH["id"]: 1}, self.PRODUCTS)
        assert [i["id"] for i in items] == ["p-watch"]
        assert total == pytest.approx(129.99)

    def test_cart_with_only_unknown_products_is_empty(self, shop):
        assert shop.calculate_cart_items({"ghost": 1}, self.PRODUCTS) == ([], 0.0)

    def test_zero_quantity_line_adds_nothing(self, shop):
        _, total = shop.calculate_cart_items({WATCH["id"]: 0}, self.PRODUCTS)
        assert total == 0

    def test_large_quantity(self, shop):
        _, total = shop.calculate_cart_items({WATCH["id"]: 1000}, self.PRODUCTS)
        assert total == pytest.approx(129_990.0)


class TestAllowedFile:
    @pytest.mark.parametrize(
        "filename",
        ["photo.png", "photo.jpg", "photo.jpeg", "anim.gif", "pic.webp", "clip.mp4", "clip.webm", "clip.ogg"],
    )
    def test_accepts_supported_extensions(self, shop, filename):
        assert shop.allowed_file(filename) is True

    @pytest.mark.parametrize("filename", ["PHOTO.PNG", "Photo.JpG", "archive.v2.png"])
    def test_extension_check_ignores_case_and_extra_dots(self, shop, filename):
        assert shop.allowed_file(filename) is True

    @pytest.mark.parametrize(
        "filename", ["virus.exe", "script.py", "page.html", "notes.txt", "photo.png.exe", "photo", "png", "", ".png"]
    )
    def test_rejects_unsupported_names(self, shop, filename):
        assert shop.allowed_file(filename) is False


class TestLookupHelpers:
    def test_validate_product_exists_found(self, shop):
        assert shop.validate_product_exists("p-watch", [WATCH, BACKPACK]) == WATCH

    def test_validate_product_exists_missing(self, shop):
        assert shop.validate_product_exists("nope", [WATCH]) is None

    def test_validate_product_exists_empty_catalogue(self, shop):
        assert shop.validate_product_exists("p-watch", []) is None

    def test_validate_order_exists(self, shop):
        order = make_order()
        assert shop.validate_order_exists(order["id"], [order]) == order
        assert shop.validate_order_exists("missing", [order]) is None


class TestOrderOwnership:
    def test_owner_is_allowed(self, shop):
        assert shop.validate_order_ownership(make_order(phone="111111"), "111111") is True

    def test_other_customer_is_denied(self, shop):
        assert shop.validate_order_ownership(make_order(phone="111111"), "222222") is False

    def test_admin_context_without_phone_is_allowed(self, shop):
        assert shop.validate_order_ownership(make_order(phone="111111"), None) is True

    def test_order_without_phone_is_denied_to_customers(self, shop):
        order = make_order()
        del order["phone"]
        assert shop.validate_order_ownership(order, "111111") is False
