import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_me(authorized_client: AsyncClient):
    response = await authorized_client.get("/api/v1/users/me")
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_update_me(authorized_client: AsyncClient):
    response = await authorized_client.put("/api/v1/users/me", json={
        "first_name": "Updated",
    })
    assert response.status_code == 200
    assert response.json()["first_name"] == "Updated"


@pytest.mark.asyncio
async def test_admin_list_users(admin_client: AsyncClient):
    response = await admin_client.get("/api/v1/users")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert len(data["items"]) > 0


@pytest.mark.asyncio
async def test_admin_get_user(admin_client: AsyncClient, test_user):
    response = await admin_client.get(f"/api/v1/users/{test_user.id}")
    assert response.status_code == 200
    assert response.json()["email"] == test_user.email


@pytest.mark.asyncio
async def test_admin_update_user_status(admin_client: AsyncClient, test_user):
    response = await admin_client.put(
        f"/api/v1/users/{test_user.id}/status",
        json={"is_active": False},
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False


@pytest.mark.asyncio
async def test_get_user_not_found(admin_client: AsyncClient):
    response = await admin_client.get("/api/v1/users/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_user_cannot_list_all_users(authorized_client: AsyncClient):
    response = await authorized_client.get("/api/v1/users")
    assert response.status_code == 403
