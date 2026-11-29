from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class AdminDashboardPage(BasePage):
    """/admin - stats, quick actions, status breakdown and anomaly alerts."""

    path = "/admin"

    BADGE = (By.CSS_SELECTOR, ".admin-badge")
    STAT_CARDS = (By.CSS_SELECTOR, ".stats-grid .stat-card")
    QUICK_ACTION_LINKS = (By.CSS_SELECTOR, "div[style*='grid-template-columns'] > a.button")
    STATUS_BREAKDOWN_ITEMS = (By.XPATH, "//h3[normalize-space()='Order Status Breakdown']/following-sibling::div[1]/div")
    ANOMALY_ITEMS = (By.XPATH, "//strong[contains(.,'Flagged Orders')]/following-sibling::ul/li")
    LOGOUT_LINK = (By.XPATH, "//a[@href='/admin/logout']")

    # ------------------------------------------------------------- reading
    def stats(self):
        """{'Products': 6, 'Total Orders': 2, 'New Orders': 1}"""
        result = {}
        for card in self.find_all(self.STAT_CARDS):
            # the CSS upper-cases labels, and Selenium returns rendered text -> read the real text node
            label = card.find_element(By.CSS_SELECTOR, ".stat-label").get_attribute("textContent").strip()
            result[label] = int(card.find_element(By.CSS_SELECTOR, ".stat-value").text.strip())
        return result

    def status_breakdown(self):
        """{'pending': 2, 'delivered': 1}"""
        result = {}
        for item in self.find_all(self.STATUS_BREAKDOWN_ITEMS):
            parts = item.find_elements(By.XPATH, "./div")
            result[parts[1].text.strip().lower()] = int(parts[0].text.strip())
        return result

    def anomalies(self):
        return [el.text.strip() for el in self.find_all(self.ANOMALY_ITEMS)]

    def quick_action_labels(self):
        return [el.find_element(By.TAG_NAME, "strong").text.strip() for el in self.find_all(self.QUICK_ACTION_LINKS)]

    def has_sign_out_control(self):
        return self.is_present(self.LOGOUT_LINK)

    # ------------------------------------------------------------- actions
    def sign_out_via_url(self):
        """The app has no sign-out button in the UI (see the known-defect test), so use the route directly."""
        self.driver.get(f"{self.base_url}/admin/logout")
        self.wait_for_path("/")

    def open_quick_action(self, href):
        """Click a quick action by its href (e.g. '/admin/add') and wait for that page."""
        self.click_and_wait_for_reload((By.CSS_SELECTOR, f"a.button[href='{href}']"))
        self.wait_for_path(href)
