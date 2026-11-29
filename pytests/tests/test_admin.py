"""Tests for admin authorization and management routes."""

import pytest
import io
from conftest import read_json

# ---------------------------------------------------------------------------
# Admin routes: authorization, products, brands, calling codes and orders
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "/admin",
        "/admin/products",
        "/admin/brands",
        "/admin/codes",
        "/admin/orders",
    ],
)
def test_admin_pages_require_admin_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_admin_dashboard_renders(admin_client):
    assert admin_client.get("/admin").status_code == 200


def test_admin_products_page_renders(admin_client):
    assert admin_client.get("/admin/products").status_code == 200


def test_admin_add_get_renders(admin_client):
    assert admin_client.get("/admin/add").status_code == 200


def test_admin_add_rejects_missing_required_fields(admin_client, app_env):
    response = admin_client.post("/admin/add", data={"name": "", "brand": "", "price": ""})
    assert response.status_code == 302
    assert len(read_json(app_env["products_path"])) == 3


def test_admin_add_rejects_non_numeric_price(admin_client, app_env):
    response = admin_client.post(
        "/admin/add",
        data={"name": "New", "brand": "Brand", "price": "abc"},
    )
    assert response.status_code == 302
    assert len(read_json(app_env["products_path"])) == 3


def test_admin_add_creates_product(admin_client, app_env):
    response = admin_client.post(
        "/admin/add",
        data={
            "name": "New Product",
            "brand": "New Brand",
            "price": "75.5",
            "description": "A test product",
            "image_url": "https://example.com/image.jpg",
            "media_urls": "https://example.com/video.mp4",
        },
    )
    assert response.status_code == 302
    saved = read_json(app_env["products_path"])
    assert saved[0]["name"] == "New Product"
    assert saved[0]["price"] == 75.5
    assert saved[0]["media"] == ["https://example.com/video.mp4"]


def test_admin_add_accepts_allowed_primary_image_upload(admin_client, app_env):
    response = admin_client.post(
        "/admin/add",
        data={
            "name": "Uploaded Product",
            "brand": "Brand",
            "price": "10",
            "primary_image": (io.BytesIO(b"fake-image"), "test.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert read_json(app_env["products_path"])[0]["imageUrl"].endswith("test.png")


def test_admin_edit_get_renders(admin_client):
    assert admin_client.get("/admin/edit/p1").status_code == 200


def test_admin_edit_unknown_product_redirects(admin_client):
    assert admin_client.get("/admin/edit/missing").status_code == 302


def test_admin_edit_updates_product(admin_client, app_env):
    response = admin_client.post(
        "/admin/edit/p1",
        data={
            "name": "Updated Jacket",
            "brand": "Updated Brand",
            "price": "125",
            "description": "Updated description",
            "image_url": "https://example.com/new.jpg",
            "media_urls": "",
        },
    )
    assert response.status_code == 302
    updated = read_json(app_env["products_path"])[0]
    assert updated["name"] == "Updated Jacket"
    assert updated["price"] == 125.0


def test_admin_delete_product(admin_client, app_env):
    response = admin_client.post("/admin/delete/p1")
    assert response.status_code == 302
    assert all(p["id"] != "p1" for p in read_json(app_env["products_path"]))


def test_admin_delete_missing_product_does_not_delete_others(admin_client, app_env):
    admin_client.post("/admin/delete/missing")
    assert len(read_json(app_env["products_path"])) == 3


def test_admin_brands_page_renders(admin_client):
    assert admin_client.get("/admin/brands").status_code == 200


def test_admin_update_brand(admin_client, app_env):
    response = admin_client.post("/admin/brands/update/p1", data={"brand": "New Brand"})
    assert response.status_code == 302
    assert read_json(app_env["products_path"])[0]["brand"] == "New Brand"


def test_admin_update_brand_rejects_empty_brand(admin_client, app_env):
    admin_client.post("/admin/brands/update/p1", data={"brand": " "})
    assert read_json(app_env["products_path"])[0]["brand"] == "North"


def test_admin_codes_page_renders(admin_client):
    assert admin_client.get("/admin/codes").status_code == 200


def test_admin_add_calling_code(admin_client, app_env):
    response = admin_client.post(
        "/admin/codes/add",
        data={"code": "+44", "name": "United Kingdom"},
    )
    assert response.status_code == 302
    assert read_json(app_env["codes_path"])[0] == {"code": "+44", "name": "United Kingdom"}


def test_admin_add_calling_code_rejects_duplicate(admin_client, app_env):
    admin_client.post("/admin/codes/add", data={"code": "+92", "name": "Pakistan"})
    assert len(read_json(app_env["codes_path"])) == 2


def test_admin_add_calling_code_rejects_missing_fields(admin_client, app_env):
    admin_client.post("/admin/codes/add", data={"code": "", "name": ""})
    assert len(read_json(app_env["codes_path"])) == 2


def test_admin_delete_calling_code(admin_client, app_env):
    admin_client.post("/admin/codes/delete", data={"code": "+1"})
    assert all(c["code"] != "+1" for c in read_json(app_env["codes_path"]))


def test_admin_orders_page_renders(admin_client):
    assert admin_client.get("/admin/orders").status_code == 200


def test_admin_view_order_marks_order_as_seen(admin_client, app_env):
    response = admin_client.get("/admin/order/o1")
    assert response.status_code == 200
    saved = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert saved["seen"] is True


def test_admin_view_missing_order_redirects(admin_client):
    assert admin_client.get("/admin/order/missing").status_code == 302


def test_admin_edit_order_get_renders(admin_client):
    assert admin_client.get("/admin/order/o1/edit").status_code == 200


def test_admin_edit_order_updates_order(admin_client, app_env):
    response = admin_client.post(
        "/admin/order/o1/edit",
        data={"phone": "111222333", "address": "Islamabad", "status": "processing"},
    )
    assert response.status_code == 302
    updated = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert updated["phone"] == "111222333"
    assert updated["address"] == "Islamabad"
    assert updated["status"] == "processing"


def test_admin_edit_order_requires_phone(admin_client, app_env):
    admin_client.post(
        "/admin/order/o1/edit",
        data={"phone": " ", "address": "Islamabad", "status": "processing"},
    )
    updated = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert updated["phone"] == "123456789"


def test_admin_update_order_status(admin_client, app_env):
    response = admin_client.post("/admin/order/o1/status", data={"status": "delivered"})
    assert response.status_code == 302
    updated = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert updated["status"] == "delivered"


def test_admin_update_order_status_requires_status(admin_client, app_env):
    admin_client.post("/admin/order/o1/status", data={"status": ""})
    updated = next(o for o in read_json(app_env["orders_path"]) if o["id"] == "o1")
    assert updated["status"] == "pending"


def test_admin_update_missing_order_status(admin_client):
    assert admin_client.post(
        "/admin/order/missing/status",
        data={"status": "delivered"},
    ).status_code == 302


def test_admin_delete_order(admin_client, app_env):
    response = admin_client.post("/admin/order/o1/delete")
    assert response.status_code == 302
    assert all(o["id"] != "o1" for o in read_json(app_env["orders_path"]))


def test_admin_delete_missing_order(admin_client, app_env):
    admin_client.post("/admin/order/missing/delete")
    assert len(read_json(app_env["orders_path"])) == 2
