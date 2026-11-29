from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class AdminCodesPage(BasePage):
    """/admin/codes - manage the country calling codes offered at login."""

    path = "/admin/codes"

    CODE_INPUT = (By.CSS_SELECTOR, "form[action='/admin/codes/add'] input[name='code']")
    NAME_INPUT = (By.CSS_SELECTOR, "form[action='/admin/codes/add'] input[name='name']")
    ADD_BUTTON = (By.CSS_SELECTOR, "form[action='/admin/codes/add'] button")
    CODE_ITEMS = (By.CSS_SELECTOR, ".admin-panel ul > li")

    def codes(self):
        """Labels like 'India (+91)', in the order shown."""
        labels = []
        for item in self.find_all(self.CODE_ITEMS):
            first_text_node = self.driver.execute_script("return arguments[0].firstChild.textContent;", item)
            labels.append(first_text_node.strip().splitlines()[0].strip())
        return labels

    def add_code(self, code, name):
        self.type_text(self.CODE_INPUT, code)
        self.type_text(self.NAME_INPUT, name)
        self.click_and_wait_for_reload(self.ADD_BUTTON)
        return self

    def code_validity(self):
        return self.validity(self.CODE_INPUT)

    def add_expecting_block(self, code="", name=""):
        if code:
            self.type_text(self.CODE_INPUT, code)
        if name:
            self.type_text(self.NAME_INPUT, name)
        self.click(self.ADD_BUTTON)
        return self

    def delete_code(self, code, confirm=True):
        button = self.find((By.CSS_SELECTOR, f"form[action='/admin/codes/delete'] input[value='{code}'] ~ button"))
        return self.click_and_answer_confirm(button, accept=confirm)
