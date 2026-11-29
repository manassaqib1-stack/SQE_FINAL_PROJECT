"""UI: admin product management - add, validate, edit, delete."""
import pytest

from tests.pages.admin_product_form_page import AddProductPage
from tests.pages.admin_products_page import AdminProductsPage
from tests.pages.home_page import HomePage
from tests.utils.data_helpers import LAMP, PRODUCTS, WATCH

IMAGE = "https://images.invalid/fan.png"  # .invalid never resolves, so no real network traffic


@pytest.fixture
def add_page(admin_dashboard):
    return AddProductPage(admin_dashboard.driver, admin_dashboard.base_url)


@pytest.fixture
def products_page(admin_dashboard):
    return AdminProductsPage(admin_dashboard.driver, admin_dashboard.base_url)


class TestAddProduct:
    @pytest.mark.smoke
    def test_new_product_is_saved_listed_and_shown_in_the_store(self, add_page):
        products = add_page.open().fill(
            name="Breeze Desk Fan", brand="Breeze", price="19.50", description="Quiet USB fan", image_url=IMAGE
        ).submit()
        assert "Product added successfully." in products.flash_messages()
        assert "Breeze Desk Fan" in products.names()
        assert products.price_of("Breeze Desk Fan") == 19.5
        assert products.brand_of("Breeze Desk Fan") == "Breeze"
        store = HomePage(products.driver, products.base_url).open()
        assert "Breeze Desk Fan" in store.product_names()
        assert store.card("Breeze Desk Fan").brand == "Breeze"

    def test_new_product_appears_first_in_the_admin_list(self, add_page):
        products = add_page.open().fill(name="Newest Thing", brand="Acme", price="5", image_url=IMAGE).submit()
        assert products.names()[0] == "Newest Thing"
        assert len(products.names()) == len(PRODUCTS) + 1

    def test_new_product_is_searchable_and_filterable_by_its_brand(self, add_page):
        add_page.open().fill(name="Breeze Desk Fan", brand="Breeze", price="19.5", image_url=IMAGE).submit()
        store = HomePage(add_page.driver, add_page.base_url).open().apply_filters(brand="Breeze")
        assert store.product_names() == ["Breeze Desk Fan"]

    def test_lowest_allowed_price_is_accepted(self, add_page):
        products = add_page.open().fill(name="Penny Item", brand="Acme", price="0.01", image_url=IMAGE).submit()
        assert products.price_of("Penny Item") == 0.01

    def test_uploaded_image_is_stored_and_used(self, add_page, tmp_path, shop):
        picture = tmp_path / "fan-photo.png"
        picture.write_bytes(
            bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8cfc0f01f0005000201a5f645400000000049454e44ae426082")
        )
        products = add_page.open().fill(name="Photo Fan", brand="Breeze", price="9.99").upload_primary_image(picture).submit()
        assert products.image_src_of("Photo Fan").endswith("/static/uploads/fan-photo.png")
        import os
        assert os.path.exists(os.path.join(shop.UPLOAD_FOLDER, "fan-photo.png"))

    def test_product_description_is_optional(self, add_page):
        products = add_page.open().fill(name="Plain Item", brand="Acme", price="3", image_url=IMAGE).submit()
        assert "Plain Item" in products.names()


class TestAddProductValidation:
    """The browser refuses to submit these - nothing reaches the server."""

    def test_empty_form_is_blocked(self, add_page, stored_products):
        add_page.open().submit_expecting_block()
        assert add_page.validity_of("name")["valueMissing"]
        assert add_page.current_path == "/admin/add"
        assert len(stored_products()) == len(PRODUCTS)

    @pytest.mark.parametrize("name", ["ab", "x"])
    def test_name_must_have_three_characters(self, add_page, name):
        add_page.open().fill(name=name, brand="Acme", price="5").submit_expecting_block()
        assert add_page.validity_of("name")["tooShort"]
        assert add_page.current_path == "/admin/add"

    def test_brand_must_have_two_characters(self, add_page):
        add_page.open().fill(name="Valid Name", brand="A", price="5").submit_expecting_block()
        assert add_page.validity_of("brand")["tooShort"]

    @pytest.mark.parametrize("price,problem", [("0", "rangeUnderflow"), ("-5", "rangeUnderflow"), ("0.001", "rangeUnderflow"), ("1000000", "rangeOverflow")])
    def test_price_boundaries(self, add_page, price, problem):
        add_page.open().fill(name="Valid Name", brand="Acme", price=price).submit_expecting_block()
        assert add_page.validity_of("price")[problem]
        assert add_page.current_path == "/admin/add"

    def test_missing_price_is_blocked(self, add_page):
        add_page.open().fill(name="Valid Name", brand="Acme").submit_expecting_block()
        assert add_page.validity_of("price")["valueMissing"]


class TestEditProduct:
    def test_form_is_prefilled_with_current_values(self, products_page):
        edit = products_page.open().edit(WATCH["name"])
        assert edit.value_of(edit.NAME_INPUT) == WATCH["name"]
        assert edit.value_of(edit.BRAND_INPUT) == WATCH["brand"]
        assert float(edit.value_of(edit.PRICE_INPUT)) == WATCH["price"]
        assert edit.value_of(edit.DESCRIPTION_INPUT) == WATCH["description"]

    @pytest.mark.smoke
    def test_edit_changes_are_saved_and_visible_in_the_store(self, products_page):
        edit = products_page.open().edit(LAMP["name"])
        products = edit.fill(name="Luma Desk Lamp Pro", price="64.25", brand="Luma").submit()
        assert "Product updated successfully." in products.flash_messages()
        assert "Luma Desk Lamp" not in products.names()
        assert products.price_of("Luma Desk Lamp Pro") == 64.25
        store = HomePage(products.driver, products.base_url).open()
        assert store.card("Luma Desk Lamp Pro").price == 64.25

    def test_blank_name_is_blocked(self, products_page):
        edit = products_page.open().edit(LAMP["name"])
        edit.fill(name="").submit_expecting_block()
        assert edit.validity_of("name")["valueMissing"]

    def test_negative_price_is_blocked(self, products_page):
        edit = products_page.open().edit(LAMP["name"])
        edit.fill(price="-1").submit_expecting_block()
        assert edit.validity_of("price")["rangeUnderflow"]


class TestDeleteProduct:
    @pytest.mark.smoke
    def test_confirming_deletes_the_product_everywhere(self, products_page):
        products_page.open()
        assert products_page.delete(LAMP["name"], confirm=True) == "Delete this product?"
        assert "Product deleted." in products_page.flash_messages()
        assert LAMP["name"] not in products_page.names()
        assert LAMP["name"] not in HomePage(products_page.driver, products_page.base_url).open().product_names()

    def test_cancelling_keeps_the_product(self, products_page, stored_products):
        products_page.open()
        assert products_page.delete(LAMP["name"], confirm=False) == "Delete this product?"
        assert LAMP["name"] in products_page.names()
        assert len(stored_products()) == len(PRODUCTS)

    def test_deleted_product_page_redirects_home(self, products_page):
        from tests.pages.product_detail_page import ProductDetailPage

        products_page.open().delete(LAMP["name"])
        ProductDetailPage(products_page.driver, products_page.base_url, LAMP["id"]).open()
        assert products_page.current_path == "/"
        assert "Product not found." in products_page.flash_messages()
