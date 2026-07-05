import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_cart(authorized_client: AsyncClient):
    response = await authorized_client.get("/api/v1/cart")
    assert response.status_code == 200
    assert "items" in response.json()


@pytest.mark.asyncio
async def test_add_to_cart(authorized_client: AsyncClient, test_product):
    response = await authorized_client.post("/api/v1/cart/items", json={
        "product_id": test_product.id,
        "quantity": 2,
    })
    assert response.status_code == 201
    data = response.json()
    assert data["product_id"] == test_product.id
    assert data["quantity"] == 2


@pytest.mark.asyncio
async def test_update_cart_item(authorized_client: AsyncClient, test_product):
    add_resp = await authorized_client.post("/api/v1/cart/items", json={
        "product_id": test_product.id,
        "quantity": 1,
    })
    item_id = add_resp.json()["id"]

    response = await authorized_client.put(f"/api/v1/cart/items/{item_id}", json={
        "quantity": 3,
    })
    assert response.status_code == 200
    assert response.json()["quantity"] == 3


@pytest.mark.asyncio
async def test_remove_from_cart(authorized_client: AsyncClient, test_product):
    add_resp = await authorized_client.post("/api/v1/cart/items", json={
        "product_id": test_product.id,
        "quantity": 1,
    })
    item_id = add_resp.json()["id"]

    response = await authorized_client.delete(f"/api/v1/cart/items/{item_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_clear_cart(authorized_client: AsyncClient, test_product):
    await authorized_client.post("/api/v1/cart/items", json={
        "product_id": test_product.id,
        "quantity": 1,
    })

    response = await authorized_client.delete("/api/v1/cart")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_cart_persistence(authorized_client: AsyncClient, test_product):
    await authorized_client.post("/api/v1/cart/items", json={
        "product_id": test_product.id,
        "quantity": 1,
    })

    response = await authorized_client.get("/api/v1/cart")
    assert len(response.json()["items"]) > 0
