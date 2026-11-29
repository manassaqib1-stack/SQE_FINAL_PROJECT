"""UI: My Orders - history, ownership, statuses and the feedback form."""
import pytest

from tests.pages.my_orders_page import MyOrdersPage
from tests.utils.data_helpers import BACKPACK, DEFAULT_PHONE, WATCH, make_item, make_order, money


@pytest.fixture
def my_orders_page(customer_home):
    return MyOrdersPage(customer_home.driver, customer_home.base_url)


def test_customer_without_orders_sees_empty_state(my_orders_page):
    my_orders_page.open()
    assert my_orders_page.empty_message_visible()
    assert "You have no recent orders yet" in my_orders_page.empty_message()


def test_orders_show_id_status_total_and_items(my_orders_page, seed_orders):
    order = seed_orders(make_order([make_item(WATCH, 2), make_item(BACKPACK)], status="shipped"))[0]
    my_orders_page.open()
    assert my_orders_page.order_ids() == [order["id"]]
    assert my_orders_page.status_of(order["id"]) == "shipped"
    assert my_orders_page.total_of(order["id"]) == pytest.approx(order["total"])
    assert my_orders_page.items_of(order["id"]) == [
        f"2 \u00d7 {WATCH['name']} \u2014 {money(2 * WATCH['price'])}",
        f"1 \u00d7 {BACKPACK['name']} \u2014 {money(BACKPACK['price'])}",
    ]


def test_newest_order_is_listed_first(my_orders_page, seed_orders):
    old, new = seed_orders(
        make_order(created_at="2026-01-01 08:00:00"),
        make_order(created_at="2026-06-01 08:00:00"),
    )
    my_orders_page.open()
    assert my_orders_page.order_ids() == [new["id"], old["id"]]


def test_customers_only_see_their_own_orders(my_orders_page, seed_orders):
    mine, theirs = seed_orders(make_order(phone=DEFAULT_PHONE), make_order(phone="5550001111"))
    my_orders_page.open()
    assert my_orders_page.order_ids() == [mine["id"]]


class TestFeedback:
    def test_feedback_form_is_not_offered_before_delivery(self, my_orders_page, seed_orders):
        order = seed_orders(make_order(status="shipped"))[0]
        my_orders_page.open()
        assert not my_orders_page.has_feedback_form(order["id"])
        assert "Feedback is available after your order is delivered." in my_orders_page.card_text(order["id"])

    @pytest.mark.smoke
    def test_delivered_order_accepts_rating_and_feedback(self, my_orders_page, seed_orders, stored_orders):
        order = seed_orders(make_order(status="delivered"))[0]
        my_orders_page.open()
        assert my_orders_page.has_feedback_form(order["id"])
        my_orders_page.submit_feedback(order["id"], 5, "Fast delivery, great quality")
        assert "Thank you for your feedback." in my_orders_page.flash_messages()
        text = my_orders_page.card_text(order["id"])
        assert "Rating: 5 / 5" in text and "Feedback: Fast delivery, great quality" in text
        assert "Your delivered order feedback is recorded." in text
        assert not my_orders_page.has_feedback_form(order["id"])
        assert stored_orders()[0]["rating"] == 5

    def test_form_is_replaced_by_thank_you_once_feedback_exists(self, my_orders_page, seed_orders):
        order = seed_orders(make_order(status="delivered", rating=4, feedback="Good"))[0]
        my_orders_page.open()
        assert not my_orders_page.has_feedback_form(order["id"])
        assert "Thank you! Your delivered order feedback is recorded." in my_orders_page.card_text(order["id"])

    def test_each_delivered_order_has_its_own_form(self, my_orders_page, seed_orders):
        first, second = seed_orders(
            make_order(status="delivered", created_at="2026-01-01 08:00:00"),
            make_order(status="delivered", created_at="2026-02-01 08:00:00"),
        )
        my_orders_page.open()
        my_orders_page.submit_feedback(first["id"], 2, "Box was damaged")
        assert not my_orders_page.has_feedback_form(first["id"])
        assert my_orders_page.has_feedback_form(second["id"])
