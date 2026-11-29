"""UI: search box, filters (brand / rating) and price sorting."""
import pytest

from tests.utils.data_helpers import (
    BACKPACK, CASE, HEADPHONES, HOODIE, LAMP, PRODUCTS, WATCH, make_item, make_order,
)

ALL_NAMES = sorted(p["name"] for p in PRODUCTS.values())


class TestSearch:
    @pytest.mark.smoke
    def test_search_by_name_returns_only_matching_product(self, home_page):
        home_page.open().search("Backpack")
        assert home_page.product_names() == [BACKPACK["name"]]

    @pytest.mark.parametrize("term", ["backpack", "BACKPACK", "BackPack"])
    def test_search_is_case_insensitive(self, home_page, term):
        home_page.open().search(term)
        assert home_page.product_names() == [BACKPACK["name"]]

    def test_search_matches_description_text(self, home_page):
        home_page.open().search("noise cancellation")
        assert home_page.product_names() == [HEADPHONES["name"]]

    def test_partial_word_matches(self, home_page):
        home_page.open().search("smart")
        assert home_page.product_names() == [WATCH["name"]]

    def test_search_term_stays_in_the_box_after_searching(self, home_page):
        home_page.open().search("lamp")
        assert home_page.search_value() == "lamp"

    def test_search_with_multiple_matches(self, home_page):
        home_page.open().search("desk")
        assert LAMP["name"] in home_page.product_names()

    def test_no_match_shows_empty_state(self, home_page):
        home_page.open().search("refrigerator")
        assert home_page.cards() == []
        assert home_page.shows_no_results_message()

    def test_blank_search_shows_everything(self, home_page):
        home_page.open().search("   ")
        assert sorted(home_page.product_names()) == ALL_NAMES

    def test_clear_button_restores_the_full_catalogue(self, home_page):
        home_page.open().search("lamp")
        assert len(home_page.cards()) == 1
        home_page.clear_search()
        assert sorted(home_page.product_names()) == ALL_NAMES
        assert home_page.search_value() == ""

    def test_active_search_shows_the_ai_search_banner(self, home_page):
        home_page.open()
        assert not home_page.ai_banner_visible()
        home_page.search("lamp")
        assert home_page.ai_banner_visible()

    def test_markup_in_search_is_escaped_not_executed(self, home_page):
        payload = "<script>alert('xss')</script>"
        home_page.open().search(payload)
        assert not home_page.alert_is_present()
        assert home_page.search_value() == payload
        assert home_page.shows_no_results_message()

    @pytest.mark.known_defect
    @pytest.mark.xfail(reason="DEFECT: the banner promises related-term search ('warm jacket' -> hoodies) but a plain "
                              "substring filter runs first, so synonyms can never match")
    def test_related_term_search_finds_semantically_similar_product(self, home_page):
        home_page.open().search("warm jacket")
        assert HOODIE["name"] in home_page.product_names()


class TestBrandFilter:
    def test_brand_dropdown_lists_every_brand_once(self, home_page):
        home_page.open()
        options = home_page.brand_options()
        assert options[0] == "All brands"
        assert sorted(options[1:]) == sorted({p["brand"] for p in PRODUCTS.values()})

    @pytest.mark.smoke
    def test_filtering_by_brand(self, home_page):
        home_page.open().apply_filters(brand="PulseTech")
        assert sorted(home_page.product_names()) == sorted([WATCH["name"], LAMP["name"]])
        assert {card.brand for card in home_page.cards()} == {"PulseTech"}

    def test_filter_selection_is_kept_after_applying(self, home_page):
        home_page.open().apply_filters(brand="Northstar")
        home_page.open_filters()
        assert home_page.selected_text(home_page.BRAND_SELECT) == "Northstar"

    def test_search_and_brand_filter_combine(self, home_page):
        home_page.open().search("lamp")
        home_page.apply_filters(brand="Northstar")  # lamp is PulseTech -> nothing left
        assert home_page.cards() == []
        assert home_page.shows_no_results_message()

    def test_reset_clears_filters(self, home_page):
        home_page.open().apply_filters(brand="SoundNest")
        assert home_page.product_names() == [HEADPHONES["name"]]
        home_page.reset_filters()
        assert sorted(home_page.product_names()) == ALL_NAMES


class TestSorting:
    @pytest.mark.smoke
    def test_price_low_to_high(self, home_page):
        home_page.open().apply_filters(sort="price_asc")
        prices = home_page.prices()
        assert prices == sorted(prices)
        assert prices[0] == CASE["price"] and prices[-1] == HEADPHONES["price"]

    def test_price_high_to_low(self, home_page):
        home_page.open().apply_filters(sort="price_desc")
        prices = home_page.prices()
        assert prices == sorted(prices, reverse=True)

    def test_sort_and_brand_filter_combine(self, home_page):
        home_page.open().apply_filters(sort="price_desc", brand="Northstar")
        assert home_page.product_names() == [BACKPACK["name"], HOODIE["name"]]

    @pytest.mark.known_defect
    @pytest.mark.xfail(reason="DEFECT: searching re-ranks results by relevance and silently discards the chosen price sort")
    def test_price_sort_is_kept_while_searching(self, home_page):
        home_page.open().search("e")  # 'e' appears in every product, so every product matches
        home_page.apply_filters(sort="price_asc")
        prices = home_page.prices()
        assert len(prices) > 2 and prices == sorted(prices)


class TestRatingFilter:
    @pytest.fixture(autouse=True)
    def _ratings(self, seed_orders):
        seed_orders(
            make_order([make_item(WATCH)], rating=5, feedback="perfect", status="delivered"),
            make_order([make_item(BACKPACK)], rating=4, feedback="good", status="delivered"),
            make_order([make_item(HEADPHONES)], rating=3, feedback="fine", status="delivered"),
        )

    @pytest.mark.parametrize(
        "rating_filter,expected",
        [
            ("5", [WATCH["name"]]),
            ("4-5", [BACKPACK["name"]]),
            ("3-4", [HEADPHONES["name"]]),
            ("2-3", []),
            ("1-2", []),
        ],
    )
    def test_rating_bands(self, home_page, rating_filter, expected):
        home_page.open().apply_filters(rating=rating_filter)
        assert home_page.product_names() == expected
        assert home_page.shows_no_results_message() is (expected == [])
