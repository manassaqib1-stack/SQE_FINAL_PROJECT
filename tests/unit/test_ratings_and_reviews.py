"""Unit tests: rating averages, review extraction and the review summary."""
import pytest

from tests.utils.data_helpers import BACKPACK, WATCH, make_item, make_order


class TestProductRatings:
    def test_no_orders(self, shop):
        assert shop.get_product_ratings("p-watch", []) == (0, 0)

    def test_average_over_several_orders(self, shop):
        orders = [make_order(rating=5), make_order(rating=4), make_order(rating=3)]
        avg, count = shop.get_product_ratings("p-watch", orders)
        assert (avg, count) == (4.0, 3)

    def test_orders_without_a_rating_are_ignored(self, shop):
        orders = [make_order(rating=5), make_order()]
        assert shop.get_product_ratings("p-watch", orders) == (5.0, 1)

    def test_orders_for_other_products_are_ignored(self, shop):
        orders = [make_order([make_item(BACKPACK)], rating=1), make_order(rating=5)]
        assert shop.get_product_ratings("p-watch", orders) == (5.0, 1)

    def test_rating_counts_once_per_matching_item_line(self, shop):
        orders = [make_order([make_item(WATCH), make_item(WATCH)], rating=4)]
        assert shop.get_product_ratings("p-watch", orders) == (4.0, 2)

    def test_product_never_rated(self, shop):
        assert shop.get_product_ratings("p-watch", [make_order([make_item(BACKPACK)], rating=5)]) == (0, 0)


class TestProductReviews:
    def test_review_needs_both_rating_and_feedback(self, shop):
        orders = [
            make_order(rating=5, feedback="Loved it"),
            make_order(rating=4, feedback=""),
            make_order(feedback="no rating given"),
            make_order(),
        ]
        reviews = shop.get_product_reviews("p-watch", orders)
        assert [r["feedback"] for r in reviews] == ["Loved it"]

    def test_review_carries_customer_name_and_date(self, shop):
        order = make_order(rating=5, feedback="Nice", name="Sara", created_at="2026-02-02 09:00:00")
        review = shop.get_product_reviews("p-watch", [order])[0]
        assert review == {"rating": 5, "feedback": "Nice", "date": "2026-02-02 09:00:00", "customer": "Sara"}

    def test_missing_name_and_date_use_defaults(self, shop):
        order = make_order(rating=3, feedback="ok")
        del order["created_at"]
        review = shop.get_product_reviews("p-watch", [order])[0]
        assert review["customer"] == "Anonymous"
        assert review["date"] == "Recently"

    def test_other_products_reviews_are_excluded(self, shop):
        orders = [make_order([make_item(BACKPACK)], rating=5, feedback="great bag")]
        assert shop.get_product_reviews("p-watch", orders) == []


class TestSummarizeReviews:
    def test_no_reviews_message(self, shop):
        assert shop.summarize_reviews([]).startswith("No review summary yet")

    def test_positive_keywords_become_pros(self, shop):
        summary = shop.summarize_reviews([{"feedback": "So comfortable... great comfort, durable too"}])
        assert "comfort" in summary and "durability" in summary

    def test_negative_keywords_become_cons(self, shop):
        summary = shop.summarize_reviews([{"feedback": "Delivery was late and it feels cheap"}])
        assert "delivery delays" in summary and "value concerns" in summary

    def test_neutral_feedback_uses_default_wording(self, shop):
        assert shop.summarize_reviews([{"feedback": "It is a product."}]) == (
            "Pros: solid overall sentiment. Cons: a few minor concerns."
        )

    def test_matching_is_case_insensitive(self, shop):
        assert "overall quality" in shop.summarize_reviews([{"feedback": "GREAT"}])

    def test_each_label_is_listed_once(self, shop):
        reviews = [{"feedback": "great"}, {"feedback": "great!!"}]
        assert shop.summarize_reviews(reviews).count("overall quality") == 1

    def test_at_most_three_pros_are_shown(self, shop):
        feedback = "comfort warm soft great love fast durable easy quality color"
        pros = shop.summarize_reviews([{"feedback": feedback}]).split("Pros: ")[1].split(". Cons")[0]
        assert len(pros.split(", ")) == 3

    def test_review_with_missing_feedback_is_tolerated(self, shop):
        assert shop.summarize_reviews([{"feedback": None}, {}]).startswith("Pros: solid overall sentiment")

    def test_pros_and_cons_can_coexist(self, shop):
        summary = shop.summarize_reviews([{"feedback": "Great quality but slow delivery"}])
        assert "overall quality" in summary and "delivery speed" in summary
