from dataclasses import dataclass

from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage, parse_money
from tests.pages.components import CartPanel


@dataclass(frozen=True)
class ProductCard:
    product_id: str
    name: str
    brand: str
    description: str
    price: float
    rating_text: str  # e.g. "5.0 / 5" or "" when the product has no ratings


class HomePage(BasePage):
    """Storefront: product grid, search, filters, sorting and the cart sidebar."""

    path = "/"

    SEARCH_INPUT = (By.NAME, "search")
    SEARCH_BUTTON = (By.XPATH, "//form[contains(@class,'search-filters')]//button[normalize-space()='Search']")
    CLEAR_LINK = (By.LINK_TEXT, "Clear")
    FILTER_PANEL = (By.CSS_SELECTOR, "details.filter-panel")
    FILTER_SUMMARY = (By.CSS_SELECTOR, "details.filter-panel > summary")
    SORT_SELECT = (By.NAME, "sort_by")
    RATING_SELECT = (By.NAME, "rating_filter")
    BRAND_SELECT = (By.NAME, "brand")
    APPLY_FILTERS_BUTTON = (By.XPATH, "//button[normalize-space()='Apply filters']")
    RESET_LINK = (By.LINK_TEXT, "Reset")
    PRODUCT_CARDS = (By.CSS_SELECTOR, ".product-grid > .product-card")
    NO_RESULTS = (By.XPATH, "//p[normalize-space()='No products found. Try a different search or filter.']")
    AI_SEARCH_BANNER = (By.XPATH, "//p[contains(.,'AI search is active')]")
    RECOMMENDED_HEADING = (By.XPATH, "//h2[normalize-space()='Recommended for you']")
    SITE_TITLE = (By.CSS_SELECTOR, "header h1")

    def __init__(self, driver, base_url, **kwargs):
        super().__init__(driver, base_url, **kwargs)
        self.cart = CartPanel(self)

    # ------------------------------------------------------------- reading
    def site_title(self):
        return self.text_of(self.SITE_TITLE)

    def cards(self):
        cards = []
        for el in self.find_all(self.PRODUCT_CARDS):
            link = el.find_element(By.CSS_SELECTOR, "h3 a")
            brand = el.find_elements(By.CSS_SELECTOR, ".product-info > p[style]")
            description = el.find_element(By.CSS_SELECTOR, ".product-info > p:not([style])").text.strip()
            rating = el.find_elements(By.XPATH, ".//span[contains(.,'/ 5')]")
            cards.append(
                ProductCard(
                    product_id=link.get_attribute("href").rsplit("/", 1)[-1],
                    name=link.text.strip(),
                    brand=brand[0].text.strip() if brand else "",
                    description=description,
                    price=parse_money(el.find_element(By.CSS_SELECTOR, ".product-footer span").text),
                    rating_text=rating[0].text.strip() if rating else "",
                )
            )
        return cards

    def product_names(self):
        return [card.name for card in self.cards()]

    def prices(self):
        return [card.price for card in self.cards()]

    def card(self, name):
        for card in self.cards():
            if card.name == name:
                return card
        raise AssertionError(f"No product card named '{name}' (found {self.product_names()})")

    def shows_no_results_message(self):
        return self.is_visible(self.NO_RESULTS)

    def search_value(self):
        return self.find(self.SEARCH_INPUT).get_attribute("value")

    def ai_banner_visible(self):
        return self.is_visible(self.AI_SEARCH_BANNER)

    def brand_options(self):
        self.open_filters()
        return self.option_texts(self.BRAND_SELECT)

    # ------------------------------------------------------------- actions
    def open_filters(self):
        panel = self.find(self.FILTER_PANEL)
        if panel.get_attribute("open") is None:
            self.click(self.FILTER_SUMMARY)
            self.wait.until(lambda d: self.find(self.FILTER_PANEL).get_attribute("open") is not None)

    def search(self, term):
        self.type_text(self.SEARCH_INPUT, term)
        self.click_and_wait_for_reload(self.SEARCH_BUTTON)
        return self

    def clear_search(self):
        self.click_and_wait_for_reload(self.CLEAR_LINK)
        return self

    def apply_filters(self, sort=None, rating=None, brand=None):
        """sort: 'price_asc'|'price_desc'; rating: '5'|'4-5'|'3-4'|'2-3'|'1-2'; brand: brand name."""
        self.open_filters()
        if sort is not None:
            self.select_by_value(self.SORT_SELECT, sort)
        if rating is not None:
            self.select_by_value(self.RATING_SELECT, rating)
        if brand is not None:
            self.select_by_value(self.BRAND_SELECT, brand)
        self.click_and_wait_for_reload(self.APPLY_FILTERS_BUTTON)
        return self

    def reset_filters(self):
        self.open_filters()
        self.click_and_wait_for_reload(self.RESET_LINK)
        return self

    def _card_element(self, name):
        for el in self.find_all(self.PRODUCT_CARDS):
            if el.find_element(By.CSS_SELECTOR, "h3 a").text.strip() == name:
                return el
        raise AssertionError(f"No product card named '{name}' (found {self.product_names()})")

    def add_to_cart(self, name):
        """Click 'Add to cart' on a card and wait for the confirmation flash message."""
        button = self._card_element(name).find_element(By.CSS_SELECTOR, ".product-footer a.button")
        self.click_element_and_wait_for_reload(button)
        self.wait_for_flash(f"Added {name} to cart.")
        return self

    def open_product(self, name):
        from tests.pages.product_detail_page import ProductDetailPage

        link = self._card_element(name).find_element(By.CSS_SELECTOR, "h3 a")
        product_id = link.get_attribute("href").rsplit("/", 1)[-1]
        self.click_element_and_wait_for_reload(link)
        return ProductDetailPage(self.driver, self.base_url, product_id)
