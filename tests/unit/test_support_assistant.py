"""Unit tests: the rule-based support chatbot."""
import pytest

from tests.utils.data_helpers import PRODUCTS, make_order

CATALOGUE = list(PRODUCTS.values())


def ask(shop, question, orders=None, phone=None):
    return shop.answer_support_question(question, CATALOGUE, orders or [], phone)


class TestAnswerSupportQuestion:
    @pytest.mark.parametrize("question", ["", "   ", None])
    def test_blank_question_prompts_the_user(self, shop, question):
        assert ask(shop, question) == "Ask me about orders, returns, shipping, or product details."

    @pytest.mark.parametrize("word", ["return", "refund", "exchange", "REFUND", "Can I get a Refund?"])
    def test_return_policy_keywords(self, shop, word):
        assert "7 days" in ask(shop, word)

    def test_order_status_for_signed_in_customer(self, shop):
        orders = [make_order(phone="555555", status="shipped", id="1001", created_at="2026-01-01 10:00:00")]
        assert ask(shop, "where is my order?", orders, "555555") == "Your latest order 1001 is currently shipped."

    def test_latest_order_is_chosen_by_created_at(self, shop):
        orders = [
            make_order(phone="555555", id="old", status="delivered", created_at="2026-01-01 10:00:00"),
            make_order(phone="555555", id="new", status="pending", created_at="2026-03-01 10:00:00"),
        ]
        assert "order new is currently pending" in ask(shop, "order status", orders, "555555")

    def test_other_customers_orders_are_not_revealed(self, shop):
        orders = [make_order(phone="999999", id="secret")]
        answer = ask(shop, "order status", orders, "555555")
        assert "secret" not in answer and "sign in" in answer

    def test_order_question_when_signed_out_asks_to_sign_in(self, shop):
        assert "sign in" in ask(shop, "track my delivery")

    def test_signed_in_customer_without_orders_is_asked_for_an_order_id(self, shop):
        assert "sign in" in ask(shop, "status please", [], "555555")

    def test_product_question_lists_matching_products(self, shop):
        answer = ask(shop, "do you sell headphones")
        assert answer.startswith("I found products that match your request:")
        assert "Mira Wireless Headphones" in answer

    def test_at_most_three_products_are_listed(self, shop):
        answer = ask(shop, "e")
        listed = answer.split(": ")[1].split(". I can")[0].split(", ")
        assert len(listed) <= 3

    def test_unrecognised_question_gets_default_help(self, shop):
        assert "orders, returns, shipping, and product details" in ask(shop, "qwertyuiop")

    def test_return_keywords_win_over_order_keywords(self, shop):
        assert "7 days" in ask(shop, "return my order")

    def test_price_question_without_product_match(self, shop):
        assert ask(shop, "how expensive is shipping to mars").startswith("I can help with order status")  # 'shipping' wins
        assert "Prices vary" in ask(shop, "expensive")
