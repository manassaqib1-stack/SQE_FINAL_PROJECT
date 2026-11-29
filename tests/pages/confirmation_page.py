from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money


class ConfirmationPage(BasePage):
    """/order/<id> - shown right after an order is placed."""

    CONTAINER = (By.CSS_SELECTOR, ".admin-panel")
    ITEMS = (By.CSS_SELECTOR, ".admin-panel ul li")
    MY_ORDERS_LINK = (By.LINK_TEXT, "My Orders")

    def _field(self, label):
        locator = (By.XPATH, f"//p[starts-with(normalize-space(),'{label}')]/strong")
        return self.text_of(locator)

    def order_id(self):
        return self._field("Order ID:")

    def phone(self):
        return self._field("Phone:")

    def delivery_address(self):
        return self._field("Delivery address:")

    def placed_at(self):
        return self._field("Placed at:")

    def total(self):
        locator = (By.XPATH, "//p[starts-with(normalize-space(),'Total:')]")
        return parse_money(self.text_of(locator))

    def items(self):
        return [el.text.strip() for el in self.find_all(self.ITEMS)]

    def go_to_my_orders(self):
        from tests.pages.my_orders_page import MyOrdersPage

        self.click_and_wait_for_reload(self.MY_ORDERS_LINK)
        return MyOrdersPage(self.driver, self.base_url)
