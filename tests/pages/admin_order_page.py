from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money


class AdminOrderPage(BasePage):
    """/admin/order/<id> - read-only order details."""

    EDIT_LINK = (By.LINK_TEXT, "Edit order")
    DELETE_BUTTON = (By.CSS_SELECTOR, "form[action$='/delete'] button")
    BACK_LINK = (By.LINK_TEXT, "Back")
    ITEMS = (By.CSS_SELECTOR, ".admin-panel ul li")

    def __init__(self, driver, base_url, order_id, **kwargs):
        super().__init__(driver, base_url, **kwargs)
        self.order_id = order_id

    @property
    def path(self):
        return f"/admin/order/{self.order_id}"

    def _field(self, label):
        locator = (By.XPATH, f"//p[strong[normalize-space()='{label}']]")
        return self.text_of(locator).split(":", 1)[1].strip()

    def phone(self):
        return self._field("Phone:")

    def status(self):
        return self._field("Status:")

    def address(self):
        return self._field("Delivery address:")

    def total(self):
        return parse_money(self._field("Total:"))

    def items(self):
        return [el.text.strip() for el in self.find_all(self.ITEMS)]

    def edit(self):
        self.click_and_wait_for_reload(self.EDIT_LINK)
        return AdminOrderEditPage(self.driver, self.base_url, self.order_id)

    def delete(self, confirm=True):
        """Delete from the details page. Accepting returns the orders list; dismissing returns the dialog text."""
        from tests.pages.admin_orders_page import AdminOrdersPage

        button = self.find(self.DELETE_BUTTON)
        text = self.click_and_answer_confirm(button, accept=confirm)
        if not confirm:
            return text
        return AdminOrdersPage(self.driver, self.base_url)

    def back(self):
        from tests.pages.admin_orders_page import AdminOrdersPage

        self.click_and_wait_for_reload(self.BACK_LINK)
        return AdminOrdersPage(self.driver, self.base_url)


class AdminOrderEditPage(BasePage):
    """/admin/order/<id>/edit"""

    PHONE_INPUT = (By.NAME, "phone")
    ADDRESS_INPUT = (By.NAME, "address")
    STATUS_SELECT = (By.NAME, "status")
    SAVE_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")

    def __init__(self, driver, base_url, order_id, **kwargs):
        super().__init__(driver, base_url, **kwargs)
        self.order_id = order_id

    @property
    def path(self):
        return f"/admin/order/{self.order_id}/edit"

    def current_status(self):
        return self.selected_text(self.STATUS_SELECT)

    def status_options(self):
        return self.option_texts(self.STATUS_SELECT)

    def phone_validity(self):
        return self.validity(self.PHONE_INPUT)

    def set_status(self, value):
        self.select_by_value(self.STATUS_SELECT, value)
        return self

    def set_phone(self, phone):
        self.type_text(self.PHONE_INPUT, phone)
        return self

    def clear_phone(self):
        self.find(self.PHONE_INPUT).clear()
        return self

    def set_address(self, address):
        self.type_text(self.ADDRESS_INPUT, address)
        return self

    def save_expecting_block(self):
        self.click(self.SAVE_BUTTON)
        return self

    def save(self):
        self.click_and_wait_for_reload(self.SAVE_BUTTON)
        return AdminOrderPage(self.driver, self.base_url, self.order_id)
