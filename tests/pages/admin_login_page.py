from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class AdminLoginPage(BasePage):
    """/admin/login"""

    path = "/admin/login"

    PASSWORD_INPUT = (By.NAME, "password")
    SIGN_IN_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")
    BACK_TO_STORE = (By.LINK_TEXT, "\u2190 Back to Store")

    def password_field_type(self):
        return self.find(self.PASSWORD_INPUT).get_attribute("type")

    def password_validity(self):
        return self.validity(self.PASSWORD_INPUT)

    def submit_expecting_block(self, password=""):
        if password:
            self.type_text(self.PASSWORD_INPUT, password)
        self.click(self.SIGN_IN_BUTTON)
        return self

    def sign_in(self, password):
        """Submit the form and return the page the app redirects to (dashboard, or the requested admin page)."""
        from tests.pages.admin_dashboard_page import AdminDashboardPage
        from tests.pages.admin_orders_page import AdminOrdersPage

        self.type_text(self.PASSWORD_INPUT, password)
        self.click_and_wait_for_reload(self.SIGN_IN_BUTTON)
        pages = {"/admin": AdminDashboardPage, "/admin/orders": AdminOrdersPage}
        return pages.get(self.current_path, AdminLoginPage)(self.driver, self.base_url)
