"""Reusable page fragments (components) shared by several pages."""
import re
from dataclasses import dataclass

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from tests.pages.base_page import parse_money


@dataclass(frozen=True)
class CartLine:
    name: str
    quantity: int
    unit_price: float


class CartPanel:
    """The 'Cart' sidebar that appears on the home page and the product detail page."""

    ITEMS = (By.CSS_SELECTOR, "aside.cart-panel .cart-item")
    EMPTY_MESSAGE = (By.XPATH, "//aside[contains(@class,'cart-panel')]//p[normalize-space()='Your cart is empty.']")
    TOTAL = (By.CSS_SELECTOR, "aside.cart-panel .cart-summary p")
    CHECKOUT_BUTTON = (By.CSS_SELECTOR, "aside.cart-panel a.checkout")

    def __init__(self, page):
        self.page = page
        self.driver = page.driver
        self.wait = page.wait

    # ------------------------------------------------------------- reading
    def lines(self):
        for _ in range(3):  # tolerate a re-render between find and read
            try:
                result = []
                for item in self.driver.find_elements(*self.ITEMS):
                    name = item.find_element(By.CSS_SELECTOR, "div > strong").text.strip()
                    quantity = int(item.find_element(By.CSS_SELECTOR, "div > p > strong").text.strip())
                    unit_price = parse_money(re.split("\u00d7", item.find_element(By.CSS_SELECTOR, "div > p").text)[-1])
                    result.append(CartLine(name, quantity, unit_price))
                return result
            except StaleElementReferenceException:
                continue
        return []

    def names(self):
        return [line.name for line in self.lines()]

    def quantity_of(self, name):
        for line in self.lines():
            if line.name == name:
                return line.quantity
        return 0

    def is_empty(self):
        return bool(self.driver.find_elements(*self.EMPTY_MESSAGE))

    def total(self):
        elements = self.driver.find_elements(*self.TOTAL)
        return parse_money(elements[0].text) if elements else 0.0

    def checkout_button_visible(self):
        return any(el.is_displayed() for el in self.driver.find_elements(*self.CHECKOUT_BUTTON))

    # ------------------------------------------------------------- actions
    def _line_element(self, name):
        for item in self.driver.find_elements(*self.ITEMS):
            if item.find_element(By.CSS_SELECTOR, "div > strong").text.strip() == name:
                return item
        raise AssertionError(f"'{name}' is not in the cart (cart has {self.names()})")

    def _act_and_wait(self, name, link_css, expected_quantity):
        item = self._line_element(name)
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        self.page.click_element(item.find_element(By.CSS_SELECTOR, link_css))
        self.page.wait_until_stale(old_page)
        self.page.wait_until_loaded()
        self.wait.until(
            lambda d: self.quantity_of(name) == expected_quantity,
            message=f"Quantity of '{name}' never became {expected_quantity}",
        )

    def increase(self, name):
        self._act_and_wait(name, "a[href^='/cart/increase/']", self.quantity_of(name) + 1)

    def decrease(self, name):
        self._act_and_wait(name, "a[href^='/cart/decrease/']", max(self.quantity_of(name) - 1, 0))

    def remove(self, name):
        self._act_and_wait(name, "a.remove-link", 0)

    def checkout(self):
        from tests.pages.checkout_page import CheckoutPage
        from tests.pages.login_page import LoginPage

        self.page.click_and_wait_for_reload(self.CHECKOUT_BUTTON)
        if self.page.current_path == "/login":
            return LoginPage(self.driver, self.page.base_url)
        return CheckoutPage(self.driver, self.page.base_url)
