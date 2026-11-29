"""UI: admin order management - list, details, edit/status, delete."""
import pytest

from tests.pages.admin_orders_page import AdminOrdersPage
from tests.utils.data_helpers import BACKPACK, DEFAULT_ADDRESS, WATCH, make_item, make_order, money


@pytest.fixture
def orders_page(admin_dashboard):
    return AdminOrdersPage(admin_dashboard.driver, admin_dashboard.base_url)


class TestOrderList:
    def test_empty_state(self, orders_page):
        orders_page.open()
        assert orders_page.no_orders_message_visible()
        assert orders_page.rows() == []

    @pytest.mark.smoke
    def test_orders_are_listed_with_phone_total_and_status(self, orders_page, seed_orders):
        a, b = seed_orders(
            make_order([make_item(WATCH)], phone="1112223333", status="pending"),
            make_order([make_item(BACKPACK, 2)], phone="4445556666", status="shipped"),
        )
        orders_page.open()
        assert orders_page.order_ids() == [a["id"], b["id"]]
        row = orders_page.row(b["id"])
        assert (row.phone, row.status) == ("4445556666", "shipped")
        assert row.total == pytest.approx(2 * BACKPACK["price"])

    def test_summary_shows_totals_and_status_counts(self, orders_page, seed_orders):
        seed_orders(make_order(status="pending"), make_order(status="pending"), make_order(status="delivered"))
        orders_page.open()
        summary = orders_page.summary_text()
        assert "Total orders: 3" in summary and "pending: 2" in summary and "delivered: 1" in summary

    def test_unseen_orders_are_marked_new(self, orders_page, seed_orders):
        fresh, old = seed_orders(make_order(seen=False), make_order(seen=True))
        orders_page.open()
        assert orders_page.row(fresh["id"]).is_new
        assert not orders_page.row(old["id"]).is_new

    def test_flagged_orders_are_listed(self, orders_page, seed_orders):
        bad = seed_orders(make_order(address=""))[0]
        orders_page.open()
        assert any(bad["id"] in text and "missing address" in text for text in orders_page.anomalies())

    def test_refresh_button_picks_up_new_orders(self, orders_page, seed_orders):
        first = seed_orders(make_order())[0]
        orders_page.open()
        assert orders_page.order_ids() == [first["id"]]
        second = make_order()
        seed_orders(first, second)  # another customer orders while the admin is looking
        orders_page.refresh()
        orders_page.wait.until(lambda d: len(orders_page.order_ids()) == 2)
        assert second["id"] in orders_page.order_ids()

    def test_auto_refresh_checkbox_starts_off(self, orders_page, seed_orders):
        seed_orders(make_order())
        assert orders_page.open().auto_refresh_enabled() is False


class TestOrderDetails:
    def test_details_show_customer_items_and_total(self, orders_page, seed_orders):
        order = seed_orders(make_order([make_item(WATCH, 2), make_item(BACKPACK)], phone="7778889999"))[0]
        detail = orders_page.open().view(order["id"])
        assert detail.heading() == f"Order {order['id']}"
        assert detail.phone() == "7778889999"
        assert detail.status() == "pending"
        assert detail.address() == DEFAULT_ADDRESS
        assert detail.total() == pytest.approx(order["total"])
        assert detail.items() == [
            f"2 \u00d7 {WATCH['name']} \u2014 {money(2 * WATCH['price'])}",
            f"1 \u00d7 {BACKPACK['name']} \u2014 {money(BACKPACK['price'])}",
        ]

    def test_opening_an_order_clears_its_new_badge(self, orders_page, seed_orders):
        order = seed_orders(make_order(seen=False))[0]
        orders_page.open()
        assert orders_page.row(order["id"]).is_new
        detail = orders_page.view(order["id"])
        orders_page = detail.back()
        assert not orders_page.row(order["id"]).is_new

    def test_back_link_returns_to_the_list(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        assert orders_page.open().view(order["id"]).back().current_path == "/admin/orders"


class TestEditOrder:
    @pytest.mark.smoke
    @pytest.mark.parametrize("status", ["processing", "shipped", "delivered", "cancelled"])
    def test_changing_status(self, orders_page, seed_orders, status):
        order = seed_orders(make_order())[0]
        edit = orders_page.open().edit(order["id"])
        assert edit.current_status() == "Pending"
        detail = edit.set_status(status).save()
        assert "Order updated successfully." in detail.flash_messages()
        assert detail.status() == status
        assert orders_page.open().row(order["id"]).status == status

    def test_status_options(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        assert orders_page.open().edit(order["id"]).status_options() == ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]

    def test_phone_and_address_can_be_corrected(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        edit = orders_page.open().edit(order["id"])
        detail = edit.set_phone("0001112222").set_address("New address, 12345 Somewhere").save()
        assert detail.phone() == "0001112222"
        assert detail.address() == "New address, 12345 Somewhere"

    def test_phone_is_required(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        edit = orders_page.open().edit(order["id"])
        edit.clear_phone().save_expecting_block()
        assert edit.phone_validity()["valueMissing"]
        assert edit.current_path == f"/admin/order/{order['id']}/edit"

    def test_edit_link_on_the_details_page(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        edit = orders_page.open().view(order["id"]).edit()
        assert edit.current_path == f"/admin/order/{order['id']}/edit"


class TestDeleteOrder:
    @pytest.mark.smoke
    def test_confirming_removes_the_order(self, orders_page, seed_orders):
        keep, drop = seed_orders(make_order(), make_order())
        orders_page.open()
        assert drop["id"] in orders_page.delete(drop["id"], confirm=True)
        assert "Order removed." in orders_page.flash_messages()
        assert orders_page.order_ids() == [keep["id"]]

    def test_cancelling_keeps_the_order(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        orders_page.open()
        assert "This cannot be undone." in orders_page.delete(order["id"], confirm=False)
        assert orders_page.order_ids() == [order["id"]]

    def test_deleting_the_last_order_shows_the_empty_state(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        orders_page.open().delete(order["id"])
        assert orders_page.no_orders_message_visible()

    def test_delete_from_the_details_page(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        remaining = orders_page.open().view(order["id"]).delete(confirm=True)
        assert remaining.current_path == "/admin/orders"
        assert remaining.order_ids() == []

    def test_cancelling_delete_on_details_page_stays_put(self, orders_page, seed_orders):
        order = seed_orders(make_order())[0]
        detail = orders_page.open().view(order["id"])
        detail.delete(confirm=False)
        assert detail.current_path == f"/admin/order/{order['id']}"
