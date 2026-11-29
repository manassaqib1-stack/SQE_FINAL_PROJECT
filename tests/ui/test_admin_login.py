"""UI: admin authentication and access control."""
import pytest

from tests.pages.admin_dashboard_page import AdminDashboardPage
from tests.pages.admin_orders_page import AdminOrdersPage


@pytest.mark.smoke
def test_correct_password_opens_the_dashboard(admin_login_page, admin_password):
    dashboard = admin_login_page.open().sign_in(admin_password)
    assert dashboard.current_path == "/admin"
    assert "Admin signed in." in dashboard.flash_messages()
    assert dashboard.heading() == "Store Management"


def test_wrong_password_is_rejected(admin_login_page):
    page = admin_login_page.open().sign_in("not-the-password")
    assert page.current_path == "/admin/login"
    assert "Invalid admin password." in page.flash_messages()


def test_password_is_case_sensitive(admin_login_page, admin_password):
    page = admin_login_page.open().sign_in(admin_password.swapcase())
    assert "Invalid admin password." in page.flash_messages()


def test_empty_password_is_blocked_by_the_browser(admin_login_page):
    admin_login_page.open().submit_expecting_block()
    assert admin_login_page.password_validity()["valueMissing"]
    assert admin_login_page.current_path == "/admin/login"


def test_password_field_is_masked(admin_login_page):
    assert admin_login_page.open().password_field_type() == "password"


def test_back_to_store_link(admin_login_page):
    admin_login_page.open().click_and_wait_for_reload(admin_login_page.BACK_TO_STORE)
    assert admin_login_page.current_path == "/"


@pytest.mark.parametrize("path", ["/admin", "/admin/products", "/admin/add", "/admin/orders", "/admin/brands", "/admin/codes"])
def test_protected_pages_redirect_guests_to_admin_login(driver, base_url, path):
    from tests.pages.admin_login_page import AdminLoginPage

    driver.get(base_url + path)
    page = AdminLoginPage(driver, base_url)
    page.wait_for_path("/admin/login")
    assert "Please sign in as admin to access that page." in page.flash_messages()


def test_after_login_the_originally_requested_page_is_opened(driver, base_url, admin_login_page, admin_password):
    driver.get(base_url + "/admin/orders")
    admin_login_page.wait_for_path("/admin/login")
    landing = admin_login_page.sign_in(admin_password)
    assert isinstance(landing, AdminOrdersPage)
    assert landing.current_path == "/admin/orders"


def test_sign_out_locks_the_admin_area_again(admin_dashboard):
    admin_dashboard.sign_out_via_url()
    assert "Admin signed out." in admin_dashboard.flash_messages()
    admin_dashboard.driver.get(admin_dashboard.base_url + "/admin")
    admin_dashboard.wait_for_path("/admin/login")


@pytest.mark.known_defect
@pytest.mark.xfail(reason="DEFECT: HOW_TO_USE.txt promises an admin Logout option but no page links to /admin/logout")
def test_dashboard_offers_a_sign_out_control(admin_dashboard):
    assert admin_dashboard.has_sign_out_control()
