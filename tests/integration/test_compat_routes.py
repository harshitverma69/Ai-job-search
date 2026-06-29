import pytest
from httpx import ASGITransport, AsyncClient

from apps.api.main import app
from core.events import reset_event_bus
from core.utils.jwt import create_access_token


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


@pytest.fixture
def auth_headers():
    token = create_access_token("test-user")
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_notifications_compat_route(client, auth_headers):
    r = await client.get("/api/v1/notifications", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert isinstance(body["data"], list)


@pytest.mark.asyncio
async def test_auto_apply_compat_route(client, auth_headers):
    r = await client.post(
        "/api/v1/auto-apply",
        json={"job_id": "j1", "approve": False},
        headers=auth_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "requires_approval" in body["data"]
