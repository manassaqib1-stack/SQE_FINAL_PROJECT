from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money


class MyOrdersPage(BasePage):
    """/my-orders - a customer's order history, status and feedback form."""

    path = "/my-orders"

    ORDER_CARDS = (By.CSS_SELECTOR, ".order-card")
    EMPTY_MESSAGE = (By.XPATH, "//p[starts-with(normalize-space(),'You have no recent orders yet')]")

    # ------------------------------------------------------------- reading
    def empty_message_visible(self):
        return self.is_visible(self.EMPTY_MESSAGE)

    def empty_message(self):
        return self.text_of(self.EMPTY_MESSAGE)

    def _card(self, order_id):
        for card in self.find_all(self.ORDER_CARDS):
            if self._field(card, "Order ID:") == order_id:
                return card
        raise AssertionError(f"Order {order_id} not found on My Orders (found {self.order_ids()})")

    @staticmethod
    def _field(card, label):
        paragraph = card.find_element(By.XPATH, f".//p[starts-with(normalize-space(),'{label}')]")
        return paragraph.text.split(":", 1)[1].strip()

    def order_ids(self):
        """Order ids in the order they are displayed (newest first)."""
        return [self._field(card, "Order ID:") for card in self.find_all(self.ORDER_CARDS)]

    def status_of(self, order_id):
        return self._field(self._card(order_id), "Status:")

    def total_of(self, order_id):
        return parse_money(self._field(self._card(order_id), "Total:"))

    def items_of(self, order_id):
        return [li.text.strip() for li in self._card(order_id).find_elements(By.CSS_SELECTOR, "ul li")]

    def has_feedback_form(self, order_id):
        return bool(self._card(order_id).find_elements(By.CSS_SELECTOR, "form[action$='/feedback']"))

    def card_text(self, order_id):
        return self._card(order_id).text

    # ------------------------------------------------------------- actions
    def submit_feedback(self, order_id, rating, feedback):
        card = self._card(order_id)
        from selenium.webdriver.support.ui import Select

        Select(card.find_element(By.NAME, "rating")).select_by_visible_text(str(rating))
        box = card.find_element(By.NAME, "feedback")
        box.clear()
        box.send_keys(feedback)
        self.click_element_and_wait_for_reload(card.find_element(By.CSS_SELECTOR, "form[action$='/feedback'] button"))
        return self
