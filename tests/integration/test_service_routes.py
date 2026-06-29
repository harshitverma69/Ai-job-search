"""Integration tests for service layer REST contracts."""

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
async def test_jobs_search_contract(client):
    r = await client.post("/api/v1/jobs/search", json={"titles": ["Engineer"], "limit": 10})
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "job_ids" in body["data"]
    assert "count" in body["data"]


@pytest.mark.asyncio
async def test_resume_generate_contract(client, auth_headers):
    r = await client.post(
        "/api/v1/resume/generate",
        json={"job_id": "j1"},
        headers=auth_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "resume_id" in body["data"]


@pytest.mark.asyncio
async def test_ats_score_contract(client, auth_headers):
    r = await client.post(
        "/api/v1/ats/score",
        json={"resume_id": "rv1", "job_id": "j1"},
        headers=auth_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert "score" in body["data"]
