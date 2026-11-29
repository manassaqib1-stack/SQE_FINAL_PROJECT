"""UI: admin dashboard - stats, quick actions, status breakdown, anomaly alerts."""
import pytest

from tests.utils.data_helpers import CASE, PRODUCTS, WATCH, make_item, make_order


@pytest.mark.smoke
def test_dashboard_counts_products_and_orders(admin_login_page, admin_password, seed_orders):
    seed_orders(make_order(seen=True), make_order(seen=True), make_order(seen=True))
    dashboard = admin_login_page.open().sign_in(admin_password)
    assert dashboard.stats() == {"Products": len(PRODUCTS), "Total Orders": 3}


def test_new_orders_badge_counts_unseen_orders(admin_login_page, admin_password, seed_orders):
    seed_orders(make_order(seen=False), make_order(seen=False), make_order(seen=True))
    dashboard = admin_login_page.open().sign_in(admin_password)
    assert dashboard.stats()["New Orders"] == 2
    assert "2 new" in dashboard.driver.find_element("tag name", "main").text


def test_no_new_orders_card_when_everything_has_been_seen(admin_login_page, admin_password, seed_orders):
    seed_orders(make_order(seen=True))
    assert "New Orders" not in admin_login_page.open().sign_in(admin_password).stats()


def test_status_breakdown(admin_login_page, admin_password, seed_orders):
    seed_orders(
        make_order(status="pending"), make_order(status="pending"),
        make_order(status="shipped"), make_order(status="delivered"),
    )
    dashboard = admin_login_page.open().sign_in(admin_password)
    assert dashboard.status_breakdown() == {"pending": 2, "shipped": 1, "delivered": 1}


def test_dashboard_without_orders_has_no_breakdown(admin_dashboard):
    assert admin_dashboard.stats() == {"Products": len(PRODUCTS), "Total Orders": 0}
    assert admin_dashboard.status_breakdown() == {}
    assert admin_dashboard.anomalies() == []


def test_order_with_missing_address_is_flagged(admin_login_page, admin_password, seed_orders):
    flagged = seed_orders(make_order(address=""), make_order())[0]
    dashboard = admin_login_page.open().sign_in(admin_password)
    (entry,) = dashboard.anomalies()
    assert f"Order {flagged['id']}" in entry and "missing address" in entry and "medium priority" in entry


def test_high_severity_when_multiple_rules_match(admin_login_page, admin_password, seed_orders):
    order = seed_orders(make_order(address="", rating=5, feedback="arrived very late", status="delivered"))[0]
    (entry,) = admin_login_page.open().sign_in(admin_password).anomalies()
    assert "high priority" in entry and "review mismatch" in entry


def test_quick_actions_are_available(admin_dashboard):
    labels = " ".join(admin_dashboard.quick_action_labels())
    for expected in ("Add Product", "Manage Products", "Brand Management", "Calling Codes", "View Orders"):
        assert expected in labels


@pytest.mark.parametrize("href", ["/admin/add", "/admin/products", "/admin/brands", "/admin/codes", "/admin/orders"])
def test_quick_actions_navigate(admin_dashboard, href):
    admin_dashboard.open_quick_action(href)
    assert admin_dashboard.current_path == href
