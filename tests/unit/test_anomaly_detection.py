"""Unit tests: admin 'AI anomaly detection' rules."""
import pytest

from tests.utils.data_helpers import BACKPACK, CASE, HEADPHONES, WATCH, make_item, make_order


def reasons_for(shop, order, *others):
    result = shop.analyze_order_anomalies([order, *others])
    return next((a["reasons"] for a in result if a["order_id"] == order["id"]), [])


class TestAnalyzeOrderAnomalies:
    def test_no_orders(self, shop):
        assert shop.analyze_order_anomalies([]) == []

    def test_ordinary_order_is_not_flagged(self, shop):
        assert shop.analyze_order_anomalies([make_order()]) == []

    def test_high_value_basket_is_flagged(self, shop):
        small = [make_order([make_item(CASE)]) for _ in range(4)]  # 12 each
        big = make_order([make_item(WATCH, 2)])  # 259.98 -> far above 2.5x the average
        assert "high-value basket" in reasons_for(shop, big, *small)

    def test_single_order_can_never_be_a_high_value_outlier(self, shop):
        assert reasons_for(shop, make_order([make_item(WATCH, 50)])) == []

    @pytest.mark.parametrize("quantity,flagged", [(1, False), (2, False)])
    def test_two_lines_are_never_a_bulk_pattern(self, shop, quantity, flagged):
        order = make_order([make_item(WATCH, quantity), make_item(BACKPACK, quantity)])
        assert ("bulk purchase pattern" in reasons_for(shop, order)) is flagged

    def test_bulk_pattern_needs_three_lines_and_at_least_100(self, shop):
        three_cheap = make_order([make_item(CASE), make_item(CASE), make_item(CASE)])  # 36 total
        assert "bulk purchase pattern" not in reasons_for(shop, three_cheap)
        three_big = make_order([make_item(WATCH), make_item(BACKPACK), make_item(HEADPHONES)])
        assert "bulk purchase pattern" in reasons_for(shop, three_big)

    @pytest.mark.parametrize("total,flagged", [(99.99, False), (100.0, True)])
    def test_bulk_pattern_total_boundary(self, shop, total, flagged):
        items = [make_item(CASE), make_item(CASE), make_item(CASE)]
        order = make_order(items, total=total)
        assert ("bulk purchase pattern" in reasons_for(shop, order)) is flagged

    @pytest.mark.parametrize("address", ["", "   "])
    def test_missing_address_is_flagged(self, shop, address):
        assert "missing address" in reasons_for(shop, make_order(address=address))

    def test_order_with_address_key_absent_is_flagged(self, shop):
        order = make_order()
        del order["address"]
        assert "missing address" in reasons_for(shop, order)

    @pytest.mark.parametrize(
        "rating,feedback,flagged",
        [
            (5, "Delivery was late and slow", True),   # happy rating, unhappy text
            (4, "slow", True),
            (3, "late", False),                          # neutral rating never mismatches
            (1, "great product, love it", True),        # unhappy rating, happy text
            (2, "excellent", True),
            (5, "great", False),                         # consistent
            (1, "terrible", False),                      # consistent
        ],
    )
    def test_review_mismatch(self, shop, rating, feedback, flagged):
        order = make_order(rating=rating, feedback=feedback)
        assert ("review mismatch" in reasons_for(shop, order)) is flagged

    def test_unrated_order_cannot_mismatch(self, shop):
        assert reasons_for(shop, make_order(feedback="slow and late")) == []

    def test_two_reasons_mean_high_severity(self, shop):
        order = make_order(address="", rating=5, feedback="very late")
        anomaly = shop.analyze_order_anomalies([order])[0]
        assert anomaly["severity"] == "high"
        assert set(anomaly["reasons"]) == {"missing address", "review mismatch"}

    def test_one_reason_means_medium_severity(self, shop):
        assert shop.analyze_order_anomalies([make_order(address="")])[0]["severity"] == "medium"

    def test_missing_phone_is_reported_as_unknown(self, shop):
        order = make_order(address="")
        del order["phone"]
        assert shop.analyze_order_anomalies([order])[0]["phone"] == "Unknown"
