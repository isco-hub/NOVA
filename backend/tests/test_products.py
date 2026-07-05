import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_products(client: AsyncClient, test_product):
    response = await client.get("/api/v1/products")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) > 0


@pytest.mark.asyncio
async def test_get_product(client: AsyncClient, test_product):
    response = await client.get(f"/api/v1/products/{test_product.slug}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Product"


@pytest.mark.asyncio
async def test_create_product_admin(client: AsyncClient, admin_headers, test_category):
    response = await client.post("/api/v1/products", json={
        "name": "New Product", "slug": "new-product",
        "price": 49.99, "quantity": 20,
        "is_active": True, "category_id": str(test_category.id),
    }, headers=admin_headers)
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_product_unauthorized(client: AsyncClient):
    response = await client.post("/api/v1/products", json={
        "name": "New Product", "slug": "new-product", "price": 49.99,
    })
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_search_products(client: AsyncClient, test_product):
    response = await client.get("/api/v1/search?q=Test")
    assert response.status_code == 200
    assert len(response.json()["items"]) > 0
