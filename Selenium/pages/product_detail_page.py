from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money
from tests.pages.components import CartPanel


class ProductDetailPage(BasePage):
    """/product/<id> - details, reviews, review summary, carousel and the cart sidebar."""

    NAME = (By.CSS_SELECTOR, ".product-detail h2")
    BRAND = (By.XPATH, "//div[contains(@class,'product-detail')]//p[starts-with(normalize-space(),'Brand:')]")
    PRICE = (By.XPATH, "//div[contains(@class,'product-detail')]//p[starts-with(normalize-space(),'\u20b9')]")
    DESCRIPTION = (By.XPATH, "//div[contains(@class,'product-detail')]//p[starts-with(normalize-space(),'\u20b9')]/following-sibling::p[1]")
    BACK_LINK = (By.LINK_TEXT, "Back to products")
    REVIEW_SUMMARY = (By.XPATH, "//strong[normalize-space()='AI review summary']/following-sibling::p")
    REVIEWS_SECTION = (By.XPATH, "//h3[starts-with(normalize-space(),'Customer Reviews')]/parent::div")
    REVIEW_TEXTS = (By.XPATH, "//h4[normalize-space()='Customer Feedback']/following-sibling::div[1]/div/p")
    REVIEW_AUTHORS = (By.XPATH, "//h4[normalize-space()='Customer Feedback']/following-sibling::div[1]/div/div[1]/div[1]/div[1]")
    SIMILAR_HEADING = (By.XPATH, "//h3[normalize-space()='Similar products you may like']")
    SIMILAR_CARD_NAMES = (By.XPATH, "//h3[normalize-space()='Similar products you may like']/following-sibling::div//article//h3/a")
    CAROUSEL_IMAGE = (By.CSS_SELECTOR, "#carousel img.content")
    CAROUSEL_NEXT = (By.ID, "next")
    CAROUSEL_PREV = (By.ID, "prev")

    def __init__(self, driver, base_url, product_id, **kwargs):
        super().__init__(driver, base_url, **kwargs)
        self.product_id = product_id
        self.cart = CartPanel(self)

    @property
    def path(self):
        return f"/product/{self.product_id}"

    # ------------------------------------------------------------- reading
    def name(self):
        return self.text_of(self.NAME)

    def brand(self):
        return self.text_of(self.BRAND)

    def price(self):
        return parse_money(self.text_of(self.PRICE))

    def description(self):
        return self.text_of(self.DESCRIPTION)

    def review_summary(self):
        return self.text_of(self.REVIEW_SUMMARY)

    def reviews_section_text(self):
        return self.text_of(self.REVIEWS_SECTION)

    def has_reviews_section(self):
        return self.is_present(self.REVIEWS_SECTION)

    def review_texts(self):
        return [el.text.strip() for el in self.find_all(self.REVIEW_TEXTS)]

    def review_authors(self):
        return [el.text.strip() for el in self.find_all(self.REVIEW_AUTHORS)]

    def similar_product_names(self):
        return [el.text.strip() for el in self.find_all(self.SIMILAR_CARD_NAMES)]

    def carousel_image_src(self):
        return self.find(self.CAROUSEL_IMAGE).get_attribute("src")

    # ------------------------------------------------------------- actions
    def add_to_cart(self):
        """Add this product to the cart. The app redirects to the home page, so that page is returned."""
        from tests.pages.home_page import HomePage

        product_name = self.name()
        locator = (By.CSS_SELECTOR, f".product-detail a.button[href='/cart/add/{self.product_id}']")
        self.click_and_wait_for_reload(locator)
        home = HomePage(self.driver, self.base_url)
        home.wait_for_flash(f"Added {product_name} to cart.")
        return home

    def next_image(self):
        before = self.carousel_image_src()
        self.click(self.CAROUSEL_NEXT)
        self.wait.until(lambda d: self.carousel_image_src() != before, message="Carousel image did not change")

    def previous_image(self):
        before = self.carousel_image_src()
        self.click(self.CAROUSEL_PREV)
        self.wait.until(lambda d: self.carousel_image_src() != before, message="Carousel image did not change")

    def back_to_products(self):
        from tests.pages.home_page import HomePage

        self.click_and_wait_for_reload(self.BACK_LINK)
        return HomePage(self.driver, self.base_url)

    def open_similar_product(self, name):
        for link in self.find_all(self.SIMILAR_CARD_NAMES):
            if link.text.strip() == name:
                product_id = link.get_attribute("href").rsplit("/", 1)[-1]
                self.click_element_and_wait_for_reload(link)
                return ProductDetailPage(self.driver, self.base_url, product_id)
        raise AssertionError(f"'{name}' is not listed as a similar product")
