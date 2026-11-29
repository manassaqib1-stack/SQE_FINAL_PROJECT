"""Unit tests: tokenising, synonym expansion, scoring and product search."""
import pytest

from tests.utils.data_helpers import BACKPACK, CASE, HOODIE, LAMP, WATCH


class TestTokenizeText:
    def test_lowercases_and_splits_on_punctuation(self, shop):
        assert shop.tokenize_text("Soft, FLEECE-lined Hoodie!") == ["soft", "fleece", "lined", "hoodie"]

    def test_removes_stopwords(self, shop):
        assert shop.tokenize_text("The best new phone") == ["phone"]

    def test_keeps_numbers(self, shop):
        assert shop.tokenize_text("iPhone 15 Pro") == ["iphone", "15", "pro"]

    @pytest.mark.parametrize("empty", [None, "", "   ", "!!!"])
    def test_empty_or_symbol_only_input_gives_no_tokens(self, shop, empty):
        assert shop.tokenize_text(empty) == []

    def test_only_stopwords_gives_no_tokens(self, shop):
        assert shop.tokenize_text("the and for with") == []


class TestExpandTokens:
    def test_known_word_expands_to_synonyms(self, shop):
        assert {"cozy", "insulated", "fleece", "heated"} <= shop.expand_tokens(["warm"])

    def test_synonym_expands_back_to_its_key(self, shop):
        expanded = shop.expand_tokens(["hoodie"])
        assert "jacket" in expanded and "pullover" in expanded

    def test_unknown_word_is_returned_unchanged(self, shop):
        assert shop.expand_tokens(["laptop"]) == {"laptop"}

    def test_empty_input_gives_empty_set(self, shop):
        assert shop.expand_tokens([]) == set()


class TestScoreProductMatch:
    def test_blank_query_scores_zero(self, shop):
        assert shop.score_product_match("", WATCH) == 0

    def test_stopword_only_query_scores_zero(self, shop):
        assert shop.score_product_match("the and", WATCH) == 0

    def test_unrelated_query_scores_zero(self, shop):
        assert shop.score_product_match("refrigerator", WATCH) == 0

    def test_matching_name_scores_higher_than_unrelated_product(self, shop):
        assert shop.score_product_match("backpack", BACKPACK) > shop.score_product_match("backpack", WATCH)

    def test_exact_single_word_name_match_score(self, shop):
        # 2 (shared token) + 2 (token in product tokens) + 1 (substring of text) = 5
        assert shop.score_product_match("backpack", BACKPACK) == 5

    def test_synonym_query_matches_even_without_shared_word(self, shop):
        assert shop.score_product_match("jacket", HOODIE) > 0

    def test_brand_is_part_of_the_searched_text(self, shop):
        assert shop.score_product_match("pulsetech", WATCH) > 0


class TestFindMatchingProducts:
    PRODUCTS = [WATCH, BACKPACK, LAMP, HOODIE, CASE]

    def test_returns_relevant_product(self, shop):
        names = [p["name"] for p in shop.find_matching_products(self.PRODUCTS, "desk lamp")]
        assert names[0] == "Luma Desk Lamp"

    def test_synonym_search_finds_cover_for_case(self, shop):
        names = [p["name"] for p in shop.find_matching_products(self.PRODUCTS, "cover")]
        assert "Phone Case" in names

    def test_no_match_returns_empty_list(self, shop):
        assert shop.find_matching_products(self.PRODUCTS, "refrigerator") == []

    def test_blank_query_returns_first_products_up_to_limit(self, shop):
        assert shop.find_matching_products(self.PRODUCTS, "   ", limit=2) == self.PRODUCTS[:2]

    def test_limit_is_respected(self, shop):
        assert len(shop.find_matching_products(self.PRODUCTS, "e", limit=3)) <= 3

    def test_limit_zero_returns_nothing(self, shop):
        assert shop.find_matching_products(self.PRODUCTS, "lamp", limit=0) == []

    def test_empty_catalogue_returns_empty_list(self, shop):
        assert shop.find_matching_products([], "lamp") == []

    def test_ties_are_ordered_alphabetically_by_name(self, shop):
        products = [
            {"id": "2", "name": "Zeta Mug", "description": "ceramic mug", "price": 5},
            {"id": "1", "name": "Alpha Mug", "description": "ceramic mug", "price": 5},
        ]
        names = [p["name"] for p in shop.find_matching_products(products, "mug")]
        assert names == ["Alpha Mug", "Zeta Mug"]

    def test_query_made_only_of_stopwords_falls_back_to_substring_match(self, shop):
        products = [{"id": "1", "name": "Theme Mug", "description": "ceramic", "price": 5}]
        assert shop.find_matching_products(products, "the") == products

    def test_missing_fields_do_not_crash(self, shop):
        assert shop.find_matching_products([{"id": "1"}], "lamp") == []
