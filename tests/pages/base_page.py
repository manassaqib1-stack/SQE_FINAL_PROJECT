"""Base class for every page object (Page Object Model).

Page objects own *locators* and *interactions*.  Tests own *assertions*.
All waiting is explicit (WebDriverWait) - there are no ``time.sleep`` calls.
"""
import os
import re
from urllib.parse import urlparse

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

DEFAULT_TIMEOUT = float(os.getenv("UI_TIMEOUT", "10"))


class BasePage:
    path = "/"

    # ---- locators shared by every page (defined in templates/base.html) ----
    MAIN = (By.CSS_SELECTOR, "main.page")
    HEADING = (By.CSS_SELECTOR, "main.page h2")
    FLASH_MESSAGES = (By.CSS_SELECTOR, ".flash-list .flash")
    NAV_LOGGED_IN_LABEL = (By.XPATH, "//nav[contains(@class,'nav')]/span[starts-with(normalize-space(),'Logged in:')]")
    NAV_LOGIN = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='Login']")
    NAV_LOGOUT = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='Logout']")
    NAV_MY_ORDERS = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='My Orders']")
    NAV_SUPPORT = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='Support']")
    NAV_STORE = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='Store']")
    NAV_ADMIN = (By.XPATH, "//nav[contains(@class,'nav')]/a[normalize-space()='Admin']")

    def __init__(self, driver, base_url, timeout=DEFAULT_TIMEOUT):
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.wait = WebDriverWait(driver, timeout)

    # ------------------------------------------------------------ navigation
    @property
    def url(self):
        return f"{self.base_url}{self.path}"

    @property
    def current_path(self):
        return urlparse(self.driver.current_url).path

    def open(self):
        self.driver.get(self.url)
        self.wait_until_loaded()
        return self

    def wait_until_loaded(self):
        self.wait.until(EC.presence_of_element_located(self.MAIN))

    def wait_for_path(self, path):
        self.wait.until(
            lambda d: urlparse(d.current_url).path == path,
            message=f"URL path never became {path!r} (was {self.current_path!r})",
        )

    def wait_for_path_startswith(self, prefix):
        self.wait.until(
            lambda d: urlparse(d.current_url).path.startswith(prefix),
            message=f"URL path never started with {prefix!r} (was {self.current_path!r})",
        )

    # ------------------------------------------------------- element helpers
    def find(self, locator):
        return self.wait.until(EC.visibility_of_element_located(locator))

    def find_all(self, locator):
        """Return currently present elements (may be empty) - does not wait."""
        return self.driver.find_elements(*locator)

    def is_present(self, locator):
        return bool(self.find_all(locator))

    def is_visible(self, locator):
        return any(el.is_displayed() for el in self.find_all(locator))

    def wait_for_visible(self, locator):
        return self.find(locator)

    def wait_for_invisible(self, locator):
        return self.wait.until(EC.invisibility_of_element_located(locator))

    def scroll_into_view(self, element):
        """Jump to ``element`` instantly before interacting with it.

        The application's stylesheet sets ``html { scroll-behavior: smooth; }``.  Selenium scrolls an
        element into view just before clicking it, and with smooth scrolling that scroll is *animated*,
        so the click is sent while the page is still moving and lands on whatever element happens to be
        under the pointer (ElementClickInterceptedException).  An explicit ``behavior: 'instant'`` scroll
        overrides the CSS and makes every click deterministic.
        """
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});",
            element,
        )
        return element

    def click_element(self, element):
        """Scroll an already-located element into view (instantly) and click it."""
        self.scroll_into_view(element).click()

    def click(self, locator):
        element = self.wait.until(EC.element_to_be_clickable(locator))
        self.click_element(element)

    def wait_until_stale(self, element):
        """Wait until ``element`` belongs to a page that has been replaced by a navigation.

        ``EC.staleness_of`` only treats StaleElementReferenceException as "gone".  While Chrome is
        tearing down the old document it can instead raise a plain WebDriverException ("Node with
        given id does not belong to the document"), which made tests fail at random.  Both mean
        the old page is gone, so both count as success here.
        """

        def _is_stale(driver):
            try:
                element.is_enabled()
                return False
            except (StaleElementReferenceException, WebDriverException):
                return True

        self.wait.until(_is_stale, message="The page did not reload after the click")

    def click_and_wait_for_reload(self, locator):
        """Click something that triggers a full page load and wait for the new page."""
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        self.click(locator)
        self.wait_until_stale(old_page)
        self.wait_until_loaded()

    def click_element_and_wait_for_reload(self, element):
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        self.wait.until(lambda d: element.is_displayed() and element.is_enabled())
        self.click_element(element)
        self.wait_until_stale(old_page)
        self.wait_until_loaded()

    def type_text(self, locator, text, clear=True):
        element = self.find(locator)
        if clear:
            element.clear()
        element.send_keys(text)
        return element

    def text_of(self, locator):
        return self.find(locator).text.strip()

    def select_by_text(self, locator, text):
        Select(self.find(locator)).select_by_visible_text(text)

    def select_by_value(self, locator, value):
        Select(self.find(locator)).select_by_value(value)

    def selected_text(self, locator):
        return Select(self.find(locator)).first_selected_option.text.strip()

    def option_texts(self, locator):
        return [o.text.strip() for o in Select(self.find(locator)).options]

    # --------------------------------------------------------------- headings
    def heading(self):
        return self.text_of(self.HEADING)

    # ----------------------------------------------------------------- flash
    def flash_messages(self):
        """Wait until at least one flash message is visible and return all of them.

        Flash messages fade in over 0.3s (CSS animation); Selenium reports empty text for an
        element that is still transparent, so we wait for real text instead of mere presence.
        """

        def _texts(driver):
            texts = [el.text.strip() for el in self.find_all(self.FLASH_MESSAGES)]
            return [t for t in texts if t] or False

        return self.wait.until(_texts, message="No flash message appeared")

    def wait_for_flash(self, expected_text):
        def _has(driver):
            return any(expected_text in el.text for el in self.find_all(self.FLASH_MESSAGES))

        self.wait.until(_has, message=f"Flash message containing {expected_text!r} never appeared")
        return expected_text

    def has_flash(self):
        return self.is_present(self.FLASH_MESSAGES)

    # ----------------------------------------------- HTML5 form validation
    def validity(self, locator):
        """Return the browser's constraint-validation state of a form control."""
        element = self.find(locator)
        return self.driver.execute_script(
            """
            const v = arguments[0].validity;
            return {valid: v.valid, valueMissing: v.valueMissing, patternMismatch: v.patternMismatch,
                    tooShort: v.tooShort, rangeUnderflow: v.rangeUnderflow, rangeOverflow: v.rangeOverflow,
                    typeMismatch: v.typeMismatch};
            """,
            element,
        )

    # --------------------------------------------------------------- dialogs
    def accept_alert(self):
        alert = self.wait.until(EC.alert_is_present())
        text = alert.text
        alert.accept()
        return text

    def dismiss_alert(self):
        alert = self.wait.until(EC.alert_is_present())
        text = alert.text
        alert.dismiss()
        return text

    def click_and_answer_confirm(self, element, accept=True):
        """Click something that opens a confirm() dialog, answer it, and return the dialog text.

        Accepting submits a form, so we wait for the resulting page load; dismissing leaves the page alone.
        """
        old_page = self.driver.find_element(By.TAG_NAME, "html")  # must be grabbed BEFORE the dialog opens
        self.click_element(element)
        alert = self.wait.until(EC.alert_is_present())
        text = alert.text
        if accept:
            alert.accept()
            self.wait_until_stale(old_page)
            self.wait_until_loaded()
        else:
            alert.dismiss()
        return text

    def alert_is_present(self):
        return EC.alert_is_present()(self.driver) is not False

    # ------------------------------------------------------ shared navigation
    def logged_in_label(self):
        labels = self.find_all(self.NAV_LOGGED_IN_LABEL)
        return labels[0].text.strip() if labels else None

    def is_logged_in(self):
        return self.logged_in_label() is not None

    def go_to_login(self):
        from tests.pages.login_page import LoginPage

        self.click_and_wait_for_reload(self.NAV_LOGIN)
        return LoginPage(self.driver, self.base_url)

    def go_to_support(self):
        from tests.pages.support_page import SupportPage

        self.click_and_wait_for_reload(self.NAV_SUPPORT)
        return SupportPage(self.driver, self.base_url)

    def go_to_my_orders(self):
        from tests.pages.my_orders_page import MyOrdersPage

        self.click_and_wait_for_reload(self.NAV_MY_ORDERS)
        return MyOrdersPage(self.driver, self.base_url)

    def go_to_store(self):
        from tests.pages.home_page import HomePage

        self.click_and_wait_for_reload(self.NAV_STORE)
        return HomePage(self.driver, self.base_url)

    def go_to_admin(self):
        """The 'Admin' nav link - lands on the dashboard or the admin login page."""
        self.click_and_wait_for_reload(self.NAV_ADMIN)

    def logout(self):
        from tests.pages.home_page import HomePage

        self.click_and_wait_for_reload(self.NAV_LOGOUT)
        return HomePage(self.driver, self.base_url)


def parse_money(text):
    """'\u20b9129.99' / 'Total: \u20b91,299.00' -> 129.99"""
    match = re.search(r"([\d,]+(?:\.\d+)?)", text.replace("\u20b9", " "))
    if not match:
        raise ValueError(f"No amount found in {text!r}")
    return float(match.group(1).replace(",", ""))


__all__ = ["BasePage", "TimeoutException", "parse_money", "DEFAULT_TIMEOUT"]
