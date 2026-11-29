from selenium.webdriver.common.by import By

from tests.pages.admin_product_form_page import EditProductPage
from tests.pages.base_page import BasePage, parse_money


class AdminProductsPage(BasePage):
    """/admin/products - list with edit / delete actions."""

    path = "/admin/products"

    CARDS = (By.CSS_SELECTOR, ".product-grid > .product-card")

    def names(self):
        return [card.find_element(By.CSS_SELECTOR, "h3").text.strip() for card in self.find_all(self.CARDS)]

    def _card(self, name):
        for card in self.find_all(self.CARDS):
            if card.find_element(By.CSS_SELECTOR, "h3").text.strip() == name:
                return card
        raise AssertionError(f"No product named '{name}' in Manage Products (found {self.names()})")

    def price_of(self, name):
        return parse_money(self._card(name).find_element(By.CSS_SELECTOR, ".product-footer span").text)

    def brand_of(self, name):
        return self._card(name).find_element(By.CSS_SELECTOR, ".product-info > p[style]").text.strip()

    def image_src_of(self, name):
        return self._card(name).find_element(By.CSS_SELECTOR, "img").get_attribute("src")

    def edit(self, name):
        card = self._card(name)
        link = card.find_element(By.CSS_SELECTOR, "a[href^='/admin/edit/']")
        product_id = link.get_attribute("href").rsplit("/", 1)[-1]
        self.click_element_and_wait_for_reload(link)
        return EditProductPage(self.driver, self.base_url, product_id)

    def delete(self, name, confirm=True):
        """Click Delete and answer the browser's confirm() dialog. Returns the dialog text."""
        button = self._card(name).find_element(By.CSS_SELECTOR, "form[action^='/admin/delete/'] button")
        return self.click_and_answer_confirm(button, accept=confirm)
