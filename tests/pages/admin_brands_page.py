from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class AdminBrandsPage(BasePage):
    """/admin/brands - assign a brand to each product."""

    path = "/admin/brands"

    def _form(self, product_id):
        return self.find((By.CSS_SELECTOR, f"form[action='/admin/brands/update/{product_id}']"))

    def current_brand(self, product_id):
        form = self._form(product_id)
        return form.find_element(By.XPATH, "./preceding-sibling::div//strong").text.strip()

    def brand_input_validity(self, product_id):
        return self.validity((By.CSS_SELECTOR, f"form[action='/admin/brands/update/{product_id}'] input[name='brand']"))

    def set_brand_expecting_block(self, product_id, brand):
        form = self._form(product_id)
        box = form.find_element(By.NAME, "brand")
        box.clear()
        if brand:
            box.send_keys(brand)
        self.click_element(form.find_element(By.CSS_SELECTOR, "button"))
        return self

    def update_brand(self, product_id, brand):
        form = self._form(product_id)
        box = form.find_element(By.NAME, "brand")
        box.clear()
        box.send_keys(brand)
        self.click_element_and_wait_for_reload(form.find_element(By.CSS_SELECTOR, "button"))
        return self
