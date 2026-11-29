from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money


class CheckoutPage(BasePage):
    """/checkout - order summary and delivery address form."""

    path = "/checkout"

    SUMMARY = (By.CSS_SELECTOR, ".cart-summary")
    GRAND_TOTAL = (By.CSS_SELECTOR, ".summary-row.total span:last-child")
    ADDRESS_INPUT = (By.ID, "address-input")
    ADDRESS_PREVIEW = (By.ID, "address-preview")
    PLACE_ORDER_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")
    CONTINUE_SHOPPING = (By.LINK_TEXT, "Continue Shopping")

    def summary_text(self):
        return self.text_of(self.SUMMARY)

    def grand_total(self):
        return parse_money(self.text_of(self.GRAND_TOTAL))

    def place_order_button_text(self):
        return self.text_of(self.PLACE_ORDER_BUTTON)

    def address_value(self):
        return self.find(self.ADDRESS_INPUT).get_attribute("value")

    def address_preview(self):
        return self.text_of(self.ADDRESS_PREVIEW)

    def wait_for_address_preview(self, expected):
        self.wait.until(lambda d: self.address_preview() == expected, message=f"Preview never showed {expected!r}")

    def enter_address(self, address):
        self.type_text(self.ADDRESS_INPUT, address)
        return self

    def address_validity(self):
        return self.validity(self.ADDRESS_INPUT)

    def try_place_order(self):
        """Click 'Place Order' without waiting for navigation (used for invalid input)."""
        self.click(self.PLACE_ORDER_BUTTON)
        return self

    def place_order(self, address=None):
        from tests.pages.confirmation_page import ConfirmationPage

        if address is not None:
            self.enter_address(address)
        self.click_and_wait_for_reload(self.PLACE_ORDER_BUTTON)
        self.wait_for_path_startswith("/order/")
        return ConfirmationPage(self.driver, self.base_url)

    def continue_shopping(self):
        from tests.pages.home_page import HomePage

        self.click_and_wait_for_reload(self.CONTINUE_SHOPPING)
        return HomePage(self.driver, self.base_url)
