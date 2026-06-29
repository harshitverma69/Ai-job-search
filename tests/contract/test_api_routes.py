"""Contract tests — verify mounted routes match contracts."""

import pytest
from httpx import ASGITransport, AsyncClient

from apps.api.main import app
from contracts.api.routes import API_ROUTES


@pytest.mark.asyncio
async def test_contract_routes_exist_in_openapi():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        schema = (await client.get("/api/openapi.json")).json()
    paths = schema["paths"]
    for route in API_ROUTES:
        if route.path in ("/events", "/agents", "/health"):
            continue
        openapi_path = f"/api/v1{route.path}"
        assert openapi_path in paths, f"Missing route: {route.method} {openapi_path}"
