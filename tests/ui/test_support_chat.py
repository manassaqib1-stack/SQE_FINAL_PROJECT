"""UI: the support assistant (chatbot)."""
import pytest

from tests.utils.data_helpers import HEADPHONES, PRODUCTS, make_order


@pytest.mark.smoke
def test_support_page_loads_with_product_hints(support_page):
    support_page.open()
    assert support_page.heading() == "AI Support Assistant"
    assert not support_page.has_answer()
    assert set(support_page.hinted_product_names()) <= {p["name"] for p in PRODUCTS.values()}
    assert len(support_page.hinted_product_names()) == 6


def test_return_policy_question(support_page):
    support_page.open().ask("What is your return policy?")
    assert "Returns are available within 7 days" in support_page.answer()


def test_product_question_lists_matching_products(support_page):
    support_page.open().ask("do you have headphones")
    assert support_page.answer().startswith("I found products that match your request:")
    assert HEADPHONES["name"] in support_page.answer()


def test_unknown_question_gets_default_help(support_page):
    support_page.open().ask("qwertyuiop")
    assert "I can answer questions about orders, returns, shipping, and product details." in support_page.answer()


def test_order_status_when_logged_out_asks_to_sign_in(support_page):
    support_page.open().ask("What is the status of my order?")
    assert "Please sign in" in support_page.answer()


def test_order_status_when_logged_in_reports_latest_order(customer_home, seed_orders):
    older, newer = seed_orders(
        make_order(status="delivered", created_at="2026-01-01 10:00:00"),
        make_order(status="shipped", created_at="2026-05-01 10:00:00"),
    )
    support = customer_home.go_to_support()
    support.ask("Where is my order?")
    assert support.answer() == f"Your latest order {newer['id']} is currently shipped."


def test_blank_question_is_blocked_by_the_browser(support_page):
    support_page.open().try_ask("")
    assert support_page.question_validity()["valueMissing"]
    assert not support_page.has_answer()


def test_conversation_history_keeps_both_questions(support_page):
    support_page.open().ask("refund policy").ask("headphones")
    questions = [q for q, _ in support_page.history()]
    assert questions == ["refund policy", "headphones"]


def test_history_only_remembers_the_last_six_questions(support_page):
    support_page.open()
    for number in range(1, 8):
        support_page.ask(f"refund question {number}")
    support_page.open()  # a fresh GET shows what the session actually stored
    questions = [q for q, _ in support_page.history()]
    assert len(questions) == 6
    assert questions[0] == "refund question 2" and questions[-1] == "refund question 7"
