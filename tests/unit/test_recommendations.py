"""Unit tests: related-product and recommended-product logic."""
from tests.utils.data_helpers import BACKPACK, CASE, HEADPHONES, HOODIE, LAMP, WATCH, make_item, make_order


class TestRelatedProducts:
    def test_never_includes_the_product_itself(self, shop):
        related = shop.get_related_products(LAMP, [WATCH, LAMP, HOODIE])
        assert LAMP["id"] not in [p["id"] for p in related]

    def test_more_similar_product_ranks_first(self, shop):
        base = {"id": "1", "name": "Trail Running Shoes", "description": "lightweight running shoes", "price": 80}
        close = {"id": "2", "name": "Road Running Shoes", "description": "cushioned running shoes", "price": 85}
        far = {"id": "3", "name": "Ceramic Mug", "description": "holds coffee", "price": 10}
        assert shop.get_related_products(base, [base, far, close])[0]["id"] == "2"

    def test_limit_is_respected(self, shop):
        products = [WATCH, BACKPACK, HEADPHONES, LAMP, HOODIE, CASE]
        assert len(shop.get_related_products(WATCH, products, limit=2)) == 2

    def test_falls_back_to_closest_price_when_nothing_is_similar(self, shop):
        base = {"id": "1", "name": "Alpha", "description": "aaa", "price": 100}
        near = {"id": "2", "name": "Beta", "description": "bbb", "price": 105}
        far = {"id": "3", "name": "Gamma", "description": "ccc", "price": 900}
        assert [p["id"] for p in shop.get_related_products(base, [base, far, near])] == ["2", "3"]

    def test_only_product_in_catalogue_has_no_related(self, shop):
        assert shop.get_related_products(WATCH, [WATCH]) == []

    def test_missing_price_does_not_crash(self, shop):
        base = {"id": "1", "name": "Alpha", "description": "x"}
        other = {"id": "2", "name": "Beta", "description": "y"}
        assert shop.get_related_products(base, [base, other]) == [other]


class TestRecommendedProducts:
    catalogue = [WATCH, BACKPACK, HEADPHONES]

    def test_most_frequent_co_purchase_ranks_first(self, shop):
        orders = [
            make_order([make_item(WATCH), make_item(BACKPACK)]),
            make_order([make_item(WATCH), make_item(BACKPACK)]),
            make_order([make_item(WATCH), make_item(HEADPHONES)]),
        ]
        recs = shop.get_recommended_products(self.catalogue, orders, WATCH["id"])
        assert [p["id"] for p in recs][:2] == [BACKPACK["id"], HEADPHONES["id"]]

    def test_no_orders_gives_no_recommendations(self, shop):
        assert shop.get_recommended_products(self.catalogue, [], WATCH["id"]) == []

    def test_unknown_product_gives_no_recommendations(self, shop):
        orders = [make_order([make_item(WATCH), make_item(BACKPACK)])]
        assert shop.get_recommended_products(self.catalogue, orders, "does-not-exist") == []

    def test_missing_product_id_gives_no_recommendations(self, shop):
        assert shop.get_recommended_products(self.catalogue, [make_order()], "") == []

    def test_product_is_never_recommended_to_itself(self, shop):
        orders = [make_order([make_item(WATCH), make_item(BACKPACK)])]
        recs = shop.get_recommended_products(self.catalogue, orders, WATCH["id"])
        assert WATCH["id"] not in [p["id"] for p in recs]

    def test_falls_back_to_related_products_when_nobody_bought_it_with_others(self, shop):
        orders = [make_order([make_item(WATCH)])]  # watch bought alone
        recs = shop.get_recommended_products(self.catalogue, orders, WATCH["id"])
        assert recs  # related-product fallback kicks in
        assert WATCH["id"] not in [p["id"] for p in recs]

    def test_limit_is_respected(self, shop):
        orders = [make_order([make_item(WATCH), make_item(BACKPACK), make_item(HEADPHONES)])]
        assert len(shop.get_recommended_products(self.catalogue, orders, WATCH["id"], limit=1)) == 1

    def test_deleted_product_in_old_order_is_ignored(self, shop):
        ghost = {"id": "deleted", "name": "Ghost", "price": 1.0}
        orders = [make_order([make_item(WATCH), make_item(ghost)])]
        recs = shop.get_recommended_products(self.catalogue, orders, WATCH["id"])
        assert "deleted" not in [p["id"] for p in recs]
