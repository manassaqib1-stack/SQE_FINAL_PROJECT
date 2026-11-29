"""Tests for search, recommendations, reviews, support and validation."""

import pytest
from conftest import application

# ---------------------------------------------------------------------------
# Search, recommendations, reviews, support and validation functions
# ---------------------------------------------------------------------------

def test_tokenize_text_removes_stopwords_and_lowercases():
    assert application.tokenize_text("The BEST Warm Jacket for You") == ["warm", "jacket"]


def test_tokenize_text_handles_none():
    assert application.tokenize_text(None) == []


def test_expand_tokens_adds_synonyms():
    expanded = application.expand_tokens(["warm", "phone"])
    assert {"warm", "cozy", "insulated", "phone", "mobile", "smartphone"} <= expanded


def test_expand_tokens_keeps_unknown_tokens():
    assert "laptop" in application.expand_tokens(["laptop"])


def test_score_product_match_returns_zero_for_empty_query(products):
    assert application.score_product_match("   ", products[0]) == 0


def test_score_product_match_finds_matching_product(products):
    assert application.score_product_match("warm jacket", products[0]) > 0


def test_find_matching_products_returns_first_items_for_empty_query(products):
    assert application.find_matching_products(products, "", limit=2) == products[:2]


def test_find_matching_products_finds_relevant_item(products):
    result = application.find_matching_products(products, "mobile cover")
    assert any(p["id"] == "p3" for p in result)


def test_find_matching_products_obeys_limit(products):
    assert len(application.find_matching_products(products, "product", limit=1)) <= 1


def test_find_matching_products_returns_empty_when_no_match(products):
    assert application.find_matching_products(products, "xyz-unavailable-item") == []


def test_get_related_products_excludes_base_product(products):
    result = application.get_related_products(products[0], products)
    assert all(p["id"] != "p1" for p in result)


def test_get_related_products_obeys_limit(products):
    assert len(application.get_related_products(products[0], products, limit=1)) <= 1


def test_get_recommended_products_returns_empty_without_orders(products):
    assert application.get_recommended_products(products, [], "p1") == []


def test_get_recommended_products_returns_empty_for_unknown_product(products, orders):
    assert application.get_recommended_products(products, orders, "missing") == []


def test_get_recommended_products_uses_copurchased_items(products):
    sample_orders = [
        {"items": [{"id": "p1"}, {"id": "p2"}]},
        {"items": [{"id": "p1"}, {"id": "p2"}]},
    ]
    result = application.get_recommended_products(products, sample_orders, "p1")
    assert result
    assert result[0]["id"] == "p2"


def test_get_recommended_products_falls_back_to_related_products(products):
    sample_orders = [{"items": [{"id": "p3"}]}]
    result = application.get_recommended_products(products, sample_orders, "p1")
    assert isinstance(result, list)


def test_summarize_reviews_returns_default_for_empty_list():
    assert "No review summary" in application.summarize_reviews([])


def test_summarize_reviews_detects_positive_feedback():
    result = application.summarize_reviews([{"feedback": "Great comfort and soft material"}])
    assert "Pros:" in result
    assert "comfort" in result


def test_summarize_reviews_detects_negative_feedback():
    result = application.summarize_reviews([{"feedback": "Slow delivery and damaged item"}])
    assert "Cons:" in result
    assert "delivery speed" in result


def test_summarize_reviews_does_not_duplicate_categories():
    result = application.summarize_reviews([
        {"feedback": "great quality"},
        {"feedback": "great quality"},
    ])
    assert result.count("overall quality") == 1


def test_analyze_order_anomalies_returns_empty_for_no_orders():
    assert application.analyze_order_anomalies([]) == []


def test_analyze_order_anomalies_detects_missing_address():
    result = application.analyze_order_anomalies([
        {"id": "o1", "total": 20, "items": [], "address": ""}
    ])
    assert result[0]["reasons"] == ["missing address"]


def test_analyze_order_anomalies_detects_bulk_purchase():
    result = application.analyze_order_anomalies([
        {"id": "o1", "total": 150, "items": [{}, {}, {}], "address": "Lahore"}
    ])
    assert "bulk purchase pattern" in result[0]["reasons"]


def test_analyze_order_anomalies_detects_review_mismatch():
    result = application.analyze_order_anomalies([
        {
            "id": "o1",
            "total": 20,
            "items": [],
            "address": "Lahore",
            "rating": 5,
            "feedback": "slow delivery",
        }
    ])
    assert "review mismatch" in result[0]["reasons"]


def test_analyze_order_anomalies_marks_multiple_reasons_high_severity():
    result = application.analyze_order_anomalies([
        {"id": "o1", "total": 150, "items": [{}, {}, {}], "address": ""}
    ])
    assert result[0]["severity"] == "high"


def test_answer_support_question_handles_empty_question(products, orders):
    assert "Ask me" in application.answer_support_question("", products, orders, None)


def test_answer_support_question_handles_returns(products, orders):
    assert "7 days" in application.answer_support_question("Can I return this?", products, orders, None)


def test_answer_support_question_returns_latest_order_status(products, orders):
    result = application.answer_support_question("track my order", products, orders, "123456789")
    assert "o1" in result
    assert "pending" in result


def test_answer_support_question_requires_login_for_order_status(products, orders):
    result = application.answer_support_question("where is my order?", products, orders, None)
    assert "sign in" in result


def test_answer_support_question_searches_products(products, orders):
    result = application.answer_support_question("warm jacket", products, orders, None)
    assert "Warm Jacket" in result


def test_answer_support_question_has_fallback(products, orders):
    result = application.answer_support_question("unrelated question", products, orders, None)
    assert "I can answer questions" in result


def test_calculate_cart_items_calculates_total(products):
    items, total = application.calculate_cart_items({"p1": 2, "p2": 1}, products)
    assert total == 250.0
    assert len(items) == 2
    assert items[0]["quantity"] == 2


def test_calculate_cart_items_ignores_unknown_products(products):
    items, total = application.calculate_cart_items({"missing": 3}, products)
    assert items == []
    assert total == 0


def test_calculate_cart_items_handles_empty_cart(products):
    assert application.calculate_cart_items({}, products) == ([], 0.0)


def test_get_product_ratings_calculates_average(orders):
    avg, count = application.get_product_ratings("p1", orders)
    assert avg == 5
    assert count == 1


def test_get_product_ratings_returns_zero_when_no_ratings():
    assert application.get_product_ratings("unknown", []) == (0, 0)


def test_get_product_reviews_returns_matching_review(orders):
    result = application.get_product_reviews("p1", orders)
    assert len(result) == 1
    assert result[0]["feedback"] == "Great quality and very comfortable"


def test_get_product_reviews_ignores_unrated_orders():
    result = application.get_product_reviews(
        "p1",
        [{"rating": None, "items": [{"id": "p1"}], "feedback": "Nice"}],
    )
    assert result == []


def test_validate_product_exists_returns_product(products):
    assert application.validate_product_exists("p1", products) == products[0]


def test_validate_product_exists_returns_none_for_missing(products):
    assert application.validate_product_exists("missing", products) is None


def test_validate_order_exists_returns_order(orders):
    assert application.validate_order_exists("o1", orders) == orders[0]


def test_validate_order_exists_returns_none_for_missing(orders):
    assert application.validate_order_exists("missing", orders) is None


def test_validate_order_ownership_accepts_matching_phone(orders):
    assert application.validate_order_ownership(orders[0], "123456789") is True


def test_validate_order_ownership_rejects_different_phone(orders):
    assert application.validate_order_ownership(orders[0], "000000000") is False


def test_validate_order_ownership_allows_admin_context(orders):
    assert application.validate_order_ownership(orders[0], None) is True


# ---------------------------------------------------------------------------
