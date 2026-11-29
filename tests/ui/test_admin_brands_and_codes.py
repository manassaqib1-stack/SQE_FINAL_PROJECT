"""UI: admin brand assignment and calling-code management."""
import pytest

from tests.pages.admin_brands_page import AdminBrandsPage
from tests.pages.admin_codes_page import AdminCodesPage
from tests.pages.home_page import HomePage
from tests.pages.login_page import LoginPage
from tests.utils.data_helpers import LAMP, WATCH


@pytest.fixture
def brands_page(admin_dashboard):
    return AdminBrandsPage(admin_dashboard.driver, admin_dashboard.base_url)


@pytest.fixture
def codes_page(admin_dashboard):
    return AdminCodesPage(admin_dashboard.driver, admin_dashboard.base_url)


class TestBrands:
    def test_current_brand_is_displayed(self, brands_page):
        brands_page.open()
        assert brands_page.current_brand(WATCH["id"]) == WATCH["brand"]

    @pytest.mark.smoke
    def test_updating_a_brand(self, brands_page):
        brands_page.open().update_brand(LAMP["id"], "Luma")
        assert f"Brand updated for {LAMP['name']}" in brands_page.flash_messages()
        assert brands_page.current_brand(LAMP["id"]) == "Luma"

    def test_new_brand_becomes_a_storefront_filter_option(self, brands_page):
        brands_page.open().update_brand(LAMP["id"], "Luma")
        store = HomePage(brands_page.driver, brands_page.base_url).open()
        assert "Luma" in store.brand_options()
        store.apply_filters(brand="Luma")
        assert store.product_names() == [LAMP["name"]]

    def test_old_brand_disappears_when_no_product_uses_it(self, brands_page):
        # SoundNest is used by exactly one product (the headphones)
        brands_page.open().update_brand("p-headphones", "AudioCo")
        assert "SoundNest" not in HomePage(brands_page.driver, brands_page.base_url).open().brand_options()

    def test_blank_brand_is_blocked(self, brands_page):
        brands_page.open().set_brand_expecting_block(LAMP["id"], "")
        assert brands_page.brand_input_validity(LAMP["id"])["valueMissing"]
        assert brands_page.current_brand(LAMP["id"]) == LAMP["brand"]


class TestCallingCodes:
    def test_existing_codes_are_listed(self, codes_page):
        assert codes_page.open().codes() == ["India (+91)", "Pakistan (+92)", "United States (+1)"]

    @pytest.mark.smoke
    def test_adding_a_code_makes_it_available_at_login(self, codes_page):
        codes_page.open().add_code("+44", "United Kingdom")
        assert "Calling code added." in codes_page.flash_messages()
        assert codes_page.codes()[0] == "United Kingdom (+44)"
        login = LoginPage(codes_page.driver, codes_page.base_url).open()
        assert "United Kingdom (+44)" in login.country_options()

    def test_customer_can_log_in_with_a_newly_added_code(self, codes_page):
        codes_page.open().add_code("+44", "United Kingdom")
        home = LoginPage(codes_page.driver, codes_page.base_url).open().login("United Kingdom (+44)", "7911123456")
        assert home.logged_in_label() == "Logged in: +44 7911123456"

    def test_duplicate_code_is_rejected(self, codes_page):
        codes_page.open().add_code("+91", "Bharat")
        assert "This calling code already exists." in codes_page.flash_messages()
        assert codes_page.codes().count("India (+91)") == 1
        assert "Bharat (+91)" not in codes_page.codes()

    def test_both_fields_are_required(self, codes_page):
        codes_page.open().add_expecting_block(code="+49")
        assert codes_page.current_path == "/admin/codes"
        assert "+49" not in " ".join(codes_page.codes())

    def test_deleting_a_code(self, codes_page):
        codes_page.open()
        assert codes_page.delete_code("+92") == "Delete this code?"
        assert "Calling code deleted." in codes_page.flash_messages()
        assert "Pakistan (+92)" not in codes_page.codes()
        assert "Pakistan (+92)" not in LoginPage(codes_page.driver, codes_page.base_url).open().country_options()

    def test_cancelling_delete_keeps_the_code(self, codes_page):
        codes_page.open().delete_code("+92", confirm=False)
        assert "Pakistan (+92)" in codes_page.codes()
