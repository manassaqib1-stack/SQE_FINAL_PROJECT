from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class LoginPage(BasePage):
    """/login - customer sign-in with country calling code + phone number."""

    path = "/login"

    COUNTRY_SELECT = (By.NAME, "country_code")
    PHONE_INPUT = (By.NAME, "phone")
    SUBMIT_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")

    def country_options(self):
        return self.option_texts(self.COUNTRY_SELECT)

    def select_country(self, visible_text):
        self.select_by_text(self.COUNTRY_SELECT, visible_text)
        return self

    def enter_phone(self, phone):
        self.type_text(self.PHONE_INPUT, phone)
        return self

    def phone_validity(self):
        return self.validity(self.PHONE_INPUT)

    def country_validity(self):
        return self.validity(self.COUNTRY_SELECT)

    def submit_expecting_block(self):
        """Click Login when the browser is expected to block the submit (invalid input)."""
        self.click(self.SUBMIT_BUTTON)
        return self

    def login(self, country="India (+91)", phone="9849008172"):
        """Fill in the form, submit, and return whichever page the app redirects to."""
        from tests.pages.checkout_page import CheckoutPage
        from tests.pages.home_page import HomePage
        from tests.pages.my_orders_page import MyOrdersPage

        self.select_country(country)
        self.enter_phone(phone)
        self.click_and_wait_for_reload(self.SUBMIT_BUTTON)
        landing = {"/checkout": CheckoutPage, "/my-orders": MyOrdersPage}.get(self.current_path, HomePage)
        return landing(self.driver, self.base_url)
