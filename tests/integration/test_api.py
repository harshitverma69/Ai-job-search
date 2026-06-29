"""Integration tests for backend API modules."""

import pytest
from httpx import ASGITransport, AsyncClient

from apps.api.main import app
from core.events import reset_event_bus


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register_and_me(client):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com", "password": "password123", "full_name": "Test User"},
    )
    assert reg.status_code == 200
    body = reg.json()
    assert body["success"] is True
    token = body["data"]["access_token"]

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["success"] is True
    assert me.json()["data"]["user_id"]


@pytest.mark.asyncio
async def test_jobs_search_public(client):
    r = await client.post(
        "/api/v1/jobs/search",
        json={"titles": ["Engineer"], "locations": ["Remote"], "limit": 10},
    )
    assert r.status_code == 200
    assert r.json()["success"] is True
    assert "count" in r.json()["data"]


@pytest.mark.asyncio
async def test_protected_route_requires_auth(client):
    r = await client.get("/api/v1/users/profile")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_list_agents(client):
    r = await client.get("/api/v1/agents/")
    assert r.status_code == 200
    assert "job_search" in r.json()["agents"]


@pytest.mark.asyncio
async def test_openapi_docs_available(client):
    r = await client.get("/api/openapi.json")
    assert r.status_code == 200
    schema = r.json()
    assert "/api/v1/auth/register" in schema["paths"]
    assert "/api/v1/jobs/search" in schema["paths"]
