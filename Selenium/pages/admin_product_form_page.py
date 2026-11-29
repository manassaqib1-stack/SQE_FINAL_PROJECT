from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class ProductFormPage(BasePage):
    """Shared behaviour of the add-product and edit-product forms."""

    NAME_INPUT = (By.NAME, "name")
    BRAND_INPUT = (By.NAME, "brand")
    PRICE_INPUT = (By.NAME, "price")
    DESCRIPTION_INPUT = (By.NAME, "description")
    IMAGE_URL_INPUT = (By.NAME, "image_url")
    PRIMARY_IMAGE_FILE = (By.NAME, "primary_image")
    MEDIA_URLS_INPUT = (By.NAME, "media_urls")
    SUBMIT_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")

    def fill(self, name=None, brand=None, price=None, description=None, image_url=None):
        fields = [
            (self.NAME_INPUT, name),
            (self.BRAND_INPUT, brand),
            (self.PRICE_INPUT, price),
            (self.DESCRIPTION_INPUT, description),
            (self.IMAGE_URL_INPUT, image_url),
        ]
        for locator, value in fields:
            if value is not None:
                self.type_text(locator, str(value))
        return self

    def upload_primary_image(self, file_path):
        # file inputs accept a path via send_keys even when styled/hidden
        self.driver.find_element(*self.PRIMARY_IMAGE_FILE).send_keys(str(file_path))
        return self

    def value_of(self, locator):
        return self.find(locator).get_attribute("value")

    def validity_of(self, field):
        locator = {"name": self.NAME_INPUT, "brand": self.BRAND_INPUT, "price": self.PRICE_INPUT}[field]
        return self.validity(locator)

    def submit_expecting_block(self):
        """Click submit when the browser should refuse to send the form."""
        self.click(self.SUBMIT_BUTTON)
        return self

    def submit(self):
        from tests.pages.admin_products_page import AdminProductsPage

        self.click_and_wait_for_reload(self.SUBMIT_BUTTON)
        self.wait_for_path("/admin/products")
        return AdminProductsPage(self.driver, self.base_url)


class AddProductPage(ProductFormPage):
    path = "/admin/add"


class EditProductPage(ProductFormPage):
    def __init__(self, driver, base_url, product_id, **kwargs):
        super().__init__(driver, base_url, **kwargs)
        self.product_id = product_id

    @property
    def path(self):
        return f"/admin/edit/{self.product_id}"
