import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_order(authorized_client: AsyncClient, test_product, test_address):
    response = await authorized_client.post("/api/v1/orders", json={
        "items": [{"product_id": test_product.id, "quantity": 2}],
        "shipping_address_id": test_address.id,
    })
    assert response.status_code == 201
    data = response.json()
    assert "order_number" in data
    assert float(data["total"]) > 0


@pytest.mark.asyncio
async def test_list_user_orders(authorized_client: AsyncClient, test_product, test_address):
    await authorized_client.post("/api/v1/orders", json={
        "items": [{"product_id": test_product.id, "quantity": 1}],
        "shipping_address_id": test_address.id,
    })

    response = await authorized_client.get("/api/v1/orders")
    assert response.status_code == 200
    assert len(response.json()["items"]) > 0


@pytest.mark.asyncio
async def test_get_order(authorized_client: AsyncClient, test_product, test_address):
    create_resp = await authorized_client.post("/api/v1/orders", json={
        "items": [{"product_id": test_product.id, "quantity": 1}],
        "shipping_address_id": test_address.id,
    })
    order_id = create_resp.json()["id"]

    response = await authorized_client.get(f"/api/v1/orders/{order_id}")
    assert response.status_code == 200
    assert response.json()["id"] == order_id


@pytest.mark.asyncio
async def test_cancel_order(authorized_client: AsyncClient, test_product, test_address):
    create_resp = await authorized_client.post("/api/v1/orders", json={
        "items": [{"product_id": test_product.id, "quantity": 1}],
        "shipping_address_id": test_address.id,
    })
    order_id = create_resp.json()["id"]

    response = await authorized_client.put(f"/api/v1/orders/{order_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_admin_list_orders(admin_client: AsyncClient):
    response = await admin_client.get("/api/v1/orders/admin/all")
    assert response.status_code == 200
    assert "items" in response.json()


@pytest.mark.asyncio
async def test_admin_update_order_status(admin_client: AsyncClient, test_product, test_address):
    create_resp = await admin_client.post("/api/v1/orders", json={
        "items": [{"product_id": test_product.id, "quantity": 1}],
        "shipping_address_id": test_address.id,
    })
    order_id = create_resp.json()["id"]

    response = await admin_client.put(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "confirmed"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


@pytest.mark.asyncio
async def test_get_order_not_found(authorized_client: AsyncClient):
    response = await authorized_client.get("/api/v1/orders/99999")
    assert response.status_code == 404
