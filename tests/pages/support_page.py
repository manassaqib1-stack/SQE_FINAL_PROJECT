from selenium.webdriver.common.by import By

from tests.pages.base_page import BasePage


class SupportPage(BasePage):
    """/support - the support chatbot."""

    path = "/support"

    QUESTION_INPUT = (By.NAME, "question")
    ASK_BUTTON = (By.CSS_SELECTOR, "form.form-card button[type='submit']")
    ANSWER_BOX = (By.XPATH, "//strong[normalize-space()='Answer:']/parent::div")
    HISTORY_ENTRIES = (By.XPATH, "//h3[normalize-space()='Recent questions']/following-sibling::div")
    PRODUCT_HINTS = (By.CSS_SELECTOR, "aside.cart-panel li strong")

    def ask(self, question):
        self.type_text(self.QUESTION_INPUT, question)
        self.click_and_wait_for_reload(self.ASK_BUTTON)
        return self

    def try_ask(self, question):
        """Submit without waiting for navigation (used when the browser should block it)."""
        self.type_text(self.QUESTION_INPUT, question)
        self.click(self.ASK_BUTTON)
        return self

    def question_validity(self):
        return self.validity(self.QUESTION_INPUT)

    def has_answer(self):
        return self.is_present(self.ANSWER_BOX)

    def answer(self):
        return self.text_of(self.ANSWER_BOX).replace("Answer:", "", 1).strip()

    def history(self):
        """List of (question, answer) pairs, oldest first."""
        pairs = []
        for entry in self.find_all(self.HISTORY_ENTRIES):
            lines = entry.find_elements(By.XPATH, "./div")
            question = lines[0].text.replace("You:", "", 1).strip()
            answer = lines[1].text.replace("Assistant:", "", 1).strip()
            pairs.append((question, answer))
        return pairs

    def hinted_product_names(self):
        return [el.text.strip() for el in self.find_all(self.PRODUCT_HINTS)]
