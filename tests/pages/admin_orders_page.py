import re
from dataclasses import dataclass

from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money


@dataclass(frozen=True)
class OrderRow:
    order_id: str
    phone: str
    total: float
    status: str
    is_new: bool


class AdminOrdersPage(BasePage):
    """/admin/orders - table of all orders."""

    path = "/admin/orders"

    ROWS = (By.CSS_SELECTOR, "table tbody tr")
    SUMMARY = (By.XPATH, "//strong[normalize-space()='Total orders:']/parent::div")
    NO_ORDERS = (By.XPATH, "//p[normalize-space()='No orders yet.']")
    REFRESH_BUTTON = (By.XPATH, "//button[normalize-space()='Refresh']")
    AUTO_REFRESH_CHECKBOX = (By.ID, "autoRefresh")
    ANOMALY_ITEMS = (By.XPATH, "//strong[normalize-space()='Flagged anomalies']/following-sibling::ul/li")

    # ------------------------------------------------------------- reading
    def rows(self):
        result = []
        for row in self.find_all(self.ROWS):
            cells = row.find_elements(By.TAG_NAME, "td")
            result.append(
                OrderRow(
                    order_id=re.match(r"\d+", cells[0].text.strip()).group(0),
                    phone=cells[1].text.strip(),
                    total=parse_money(cells[3].text),
                    status=cells[4].text.strip(),
                    is_new=bool(cells[0].find_elements(By.CSS_SELECTOR, "span")),
                )
            )
        return result

    def order_ids(self):
        return [row.order_id for row in self.rows()]

    def row(self, order_id):
        for row in self.rows():
            if row.order_id == order_id:
                return row
        raise AssertionError(f"Order {order_id} is not listed (found {self.order_ids()})")

    def summary_text(self):
        return self.text_of(self.SUMMARY)

    def no_orders_message_visible(self):
        return self.is_visible(self.NO_ORDERS)

    def anomalies(self):
        return [el.text.strip() for el in self.find_all(self.ANOMALY_ITEMS)]

    def auto_refresh_enabled(self):
        return self.find(self.AUTO_REFRESH_CHECKBOX).is_selected()

    # ------------------------------------------------------------- actions
    def _row_element(self, order_id):
        for row in self.find_all(self.ROWS):
            if re.match(r"\d+", row.find_elements(By.TAG_NAME, "td")[0].text.strip()).group(0) == order_id:
                return row
        raise AssertionError(f"Order {order_id} is not listed (found {self.order_ids()})")

    def view(self, order_id):
        from tests.pages.admin_order_page import AdminOrderPage

        link = self._row_element(order_id).find_element(By.CSS_SELECTOR, f"a[href='/admin/order/{order_id}']")
        self.click_element_and_wait_for_reload(link)
        return AdminOrderPage(self.driver, self.base_url, order_id)

    def edit(self, order_id):
        from tests.pages.admin_order_page import AdminOrderEditPage

        link = self._row_element(order_id).find_element(By.CSS_SELECTOR, f"a[href='/admin/order/{order_id}/edit']")
        self.click_element_and_wait_for_reload(link)
        return AdminOrderEditPage(self.driver, self.base_url, order_id)

    def delete(self, order_id, confirm=True):
        button = self._row_element(order_id).find_element(By.CSS_SELECTOR, "form[action$='/delete'] button")
        return self.click_and_answer_confirm(button, accept=confirm)

    def refresh(self):
        self.click_and_wait_for_reload(self.REFRESH_BUTTON)
        return self
