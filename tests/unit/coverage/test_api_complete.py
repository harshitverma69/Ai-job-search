"""100% coverage for apps/api modules."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from starlette.exceptions import HTTPException as StarletteHTTPException

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from apps.api.main import create_app, lifespan
from apps.api.middleware.error_handler import register_exception_handlers
from apps.api.middleware.logging_middleware import LoggingMiddleware
from apps.api.middleware.rate_limit import RateLimitMiddleware
from apps.api.middleware.request_id import RequestIdMiddleware
from core.config import get_settings
from core.events import reset_event_bus
from core.exceptions import CareerOSError, ValidationError
from core.orchestration.agent_runner import AgentExecutionResult
from core.utils.jwt import create_access_token


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    import core.events.bus as bus_module

    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "false")
    monkeypatch.setenv("EVENT_BUS_REDIS_CONSUME", "false")
    bus_module._bus = None
    reset_event_bus()
    get_settings.cache_clear()
    yield
    bus_module._bus = None
    reset_event_bus()
    get_settings.cache_clear()


@pytest.fixture
async def client():
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# lifespan
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_lifespan_mongodb_and_qdrant_success():
    test_app = FastAPI()
    with (
        patch.object(get_settings(), "mongodb_uri", "mongodb://localhost:27017"),
        patch("infrastructure.db.connection.mongodb.connect_mongodb", new_callable=AsyncMock) as connect_mongo,
        patch("infrastructure.db.connection.mongodb.disconnect_mongodb", new_callable=AsyncMock) as disconnect_mongo,
        patch("infrastructure.db.connection.qdrant.connect_qdrant") as connect_qdrant,
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant") as disconnect_qdrant,
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections") as setup_qdrant,
    ):
        async with lifespan(test_app):
            connect_mongo.assert_awaited_once()
            connect_qdrant.assert_called_once()
            setup_qdrant.assert_called_once()
        disconnect_qdrant.assert_called_once()
        disconnect_mongo.assert_awaited_once()


@pytest.mark.asyncio
async def test_lifespan_mongodb_connect_exception():
    test_app = FastAPI()
    with (
        patch.object(get_settings(), "mongodb_uri", "mongodb://localhost:27017"),
        patch(
            "infrastructure.db.connection.mongodb.connect_mongodb",
            new_callable=AsyncMock,
            side_effect=ConnectionError("mongo down"),
        ),
        patch("infrastructure.db.connection.qdrant.connect_qdrant", side_effect=RuntimeError("qdrant down")),
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant", side_effect=RuntimeError("noop")),
        patch(
            "infrastructure.db.connection.mongodb.disconnect_mongodb",
            new_callable=AsyncMock,
            side_effect=RuntimeError("disconnect fail"),
        ),
    ):
        async with lifespan(test_app):
            pass


@pytest.mark.asyncio
async def test_lifespan_no_mongodb_uri():
    test_app = FastAPI()
    with (
        patch.object(get_settings(), "mongodb_uri", ""),
        patch("infrastructure.db.connection.qdrant.connect_qdrant"),
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant"),
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
    ):
        async with lifespan(test_app):
            pass


# ---------------------------------------------------------------------------
# agents router
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_agents_list(client):
    r = await client.get("/api/v1/agents/")
    assert r.status_code == 200
    assert "job_search" in r.json()["agents"]


@pytest.mark.asyncio
async def test_agents_run_unknown_404(client):
    r = await client.post("/api/v1/agents/nonexistent_agent/run", json={"user_id": "u1"})
    assert r.status_code == 404
    assert "not found" in r.json()["error"]["message"].lower()


@pytest.mark.asyncio
async def test_agents_run_failed_422(client):
    failed = AgentExecutionResult(
        agent="memory",
        status="failed",
        error="agent exploded",
        events=["failure"],
    )
    with patch("apps.api.routers.agents.get_agent_runner") as mock_runner:
        mock_runner.return_value.run = AsyncMock(return_value=failed)
        r = await client.post(
            "/api/v1/agents/memory/run",
            json={"user_id": "u1", "input": {"query": "test"}},
        )
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["message"]  # wrapped error envelope


@pytest.mark.asyncio
async def test_agents_run_success(client):
    success = AgentExecutionResult(
        agent="memory",
        status="success",
        output={"entries": []},
        events=["memory.updated"],
        execution_log={"steps": 1},
    )
    with patch("apps.api.routers.agents.get_agent_runner") as mock_runner:
        mock_runner.return_value.run = AsyncMock(return_value=success)
        r = await client.post(
            "/api/v1/agents/memory/run",
            json={"user_id": "u1", "input": {"query": "engineer"}},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "success"
    assert data["agent"] == "memory"


# ---------------------------------------------------------------------------
# compat router
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_compat_profile_routes(client):
    profile = {"user_id": "dev-user", "full_name": "Dev User", "email": "dev@example.com"}
    with patch("apps.api.routers.compat._users") as mock_users:
        svc = AsyncMock()
        svc.get_profile = AsyncMock(return_value=profile)
        svc.update_profile = AsyncMock(return_value={**profile, "skills": ["Python"]})
        mock_users.return_value = svc

        headers = {"X-User-Id": "dev-user"}
        get_r = await client.get("/api/v1/profile", headers=headers)
        assert get_r.status_code == 200
        assert get_r.json()["success"] is True
        assert get_r.json()["data"]["full_name"] == "Dev User"

        put_r = await client.put(
            "/api/v1/profile",
            headers=headers,
            json={"full_name": "Dev User", "skills": ["Python"]},
        )
        assert put_r.status_code == 200
        assert put_r.json()["data"]["skills"] == ["Python"]


@pytest.mark.asyncio
async def test_compat_auto_apply(client):
    with patch("apps.api.routers.compat._apply") as mock_apply:
        svc = AsyncMock()
        svc.apply = AsyncMock(return_value={"status": "submitted", "application_id": "app-1"})
        mock_apply.return_value = svc

        r = await client.post(
            "/api/v1/auto-apply",
            headers={"X-User-Id": "dev-user"},
            json={"job_id": "j1", "approve": True, "apply_url": "https://example.com/apply"},
        )
        assert r.status_code == 200
        assert r.json()["data"]["status"] == "submitted"


@pytest.mark.asyncio
async def test_compat_notifications_with_weekly_activity(client):
    with patch("apps.api.routers.compat._apply") as mock_apply:
        svc = AsyncMock()
        svc.analytics = AsyncMock(
            return_value={"total": 5, "applications_this_week": 2},
        )
        mock_apply.return_value = svc

        r = await client.get("/api/v1/notifications", headers={"X-User-Id": "dev-user"})
        assert r.status_code == 200
        notifications = r.json()["data"]
        assert len(notifications) == 2
        assert notifications[1]["id"] == "weekly-activity"


# ---------------------------------------------------------------------------
# auth dependencies
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_current_user_id_dev_header():
    from starlette.requests import Request

    scope = {"type": "http", "headers": [(b"x-user-id", b"header-user")], "method": "GET", "path": "/"}
    request = Request(scope)
    user_id = await get_current_user_id(request, credentials=None)
    assert user_id == "header-user"
    assert request.state.user_id == "header-user"


@pytest.mark.asyncio
async def test_get_current_user_id_jwt(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    from fastapi.security import HTTPAuthorizationCredentials
    from starlette.requests import Request

    token = create_access_token("jwt-user-99")
    scope = {"type": "http", "headers": [], "method": "GET", "path": "/"}
    request = Request(scope)
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    user_id = await get_current_user_id(request, credentials=creds)
    assert user_id == "jwt-user-99"


@pytest.mark.asyncio
async def test_get_current_user_id_missing_auth(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    from starlette.requests import Request

    scope = {"type": "http", "headers": [], "method": "GET", "path": "/"}
    request = Request(scope)
    with pytest.raises(HTTPException) as exc:
        await get_current_user_id(request, credentials=None)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_id_invalid_token(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    from fastapi.security import HTTPAuthorizationCredentials
    from starlette.requests import Request

    scope = {"type": "http", "headers": [], "method": "GET", "path": "/"}
    request = Request(scope)
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="not-valid")
    with pytest.raises(HTTPException) as exc:
        await get_current_user_id(request, credentials=creds)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_get_optional_user_id_paths():
    from fastapi.security import HTTPAuthorizationCredentials
    from starlette.requests import Request

    scope = {"type": "http", "headers": [], "method": "GET", "path": "/"}
    request = Request(scope)
    assert await get_optional_user_id(request, credentials=None) is None

    token = create_access_token("optional-user")
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    user_id = await get_optional_user_id(request, credentials=creds)
    assert user_id == "optional-user"

    bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad-token")
    assert await get_optional_user_id(request, credentials=bad_creds) is None


# ---------------------------------------------------------------------------
# middleware + error handlers
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_error_handlers():
    app = FastAPI()
    app.add_middleware(RequestIdMiddleware)
    register_exception_handlers(app)

    @app.get("/career-os-error")
    async def raise_career_os():
        raise ValidationError("bad field", {"field": "x"})

    @app.get("/validation")
    async def raise_validation():
        from fastapi import Query

        Query(...)  # noqa: B018 — force no-op; use real validation below

    @app.get("/http-error")
    async def raise_http():
        raise StarletteHTTPException(status_code=403, detail="Forbidden")

    @app.get("/unhandled")
    async def raise_unhandled():
        raise RuntimeError("boom")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r1 = await ac.get("/career-os-error")
        assert r1.status_code == 400
        assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

        r2 = await ac.get("/http-error")
        assert r2.status_code == 403
        assert r2.json()["error"]["code"] == "HTTP_ERROR"

        r3 = await ac.get("/unhandled")
        assert r3.status_code == 500
        assert r3.json()["error"]["code"] == "INTERNAL_ERROR"


@pytest.mark.asyncio
async def test_error_handler_validation_error():
    from fastapi import Query

    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/needs-q")
    async def needs_query(q: str = Query(...)):
        return {"q": q}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/needs-q")
        assert r.status_code == 422
        assert r.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_logging_middleware_success_and_failure():
    app = FastAPI()
    app.add_middleware(LoggingMiddleware)

    @app.get("/ok")
    async def ok_route():
        return {"ok": True}

    @app.get("/fail")
    async def fail_route():
        raise RuntimeError("middleware fail")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ok = await ac.get("/ok")
        assert ok.status_code == 200
        fail = await ac.get("/fail")
        assert fail.status_code == 500


@pytest.mark.asyncio
async def test_rate_limit_middleware(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
    get_settings.cache_clear()

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/api/v1/health")
    async def health():
        return {"status": "healthy"}

    @app.get("/limited")
    async def limited():
        return {"ok": True}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        first = await ac.get("/limited")
        assert first.status_code == 200
        second = await ac.get("/limited")
        assert second.status_code == 429
        assert second.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        health_r = await ac.get("/api/v1/health")
        assert health_r.status_code == 200


@pytest.mark.asyncio
async def test_rate_limit_client_key_variants():
    middleware = RateLimitMiddleware(FastAPI())
    req_user = MagicMock()
    req_user.state.user_id = "u-rate"
    req_user.headers = {}
    req_user.client = MagicMock(host="127.0.0.1")
    assert middleware._client_key(req_user) == "user:u-rate"

    req_ip = MagicMock()
    req_ip.state = MagicMock(user_id=None)
    req_ip.headers = {"X-Forwarded-For": "1.2.3.4, 5.6.7.8"}
    req_ip.client = MagicMock(host="127.0.0.1")
    assert middleware._client_key(req_ip) == "ip:1.2.3.4"

    req_unknown = MagicMock()
    req_unknown.state = MagicMock(user_id=None)
    req_unknown.headers = {}
    req_unknown.client = None
    assert middleware._client_key(req_unknown) == "ip:unknown"


# ---------------------------------------------------------------------------
# events router
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_events_list(client):
    from core.events import DomainEvent, EventType, get_event_bus

    bus = get_event_bus()
    await bus.publish(
        DomainEvent(
            event_type=EventType.JOB_FOUND,
            aggregate_id="j-events",
            aggregate_type="job",
            payload={"title": "Engineer"},
        ),
        skip_idempotency=True,
    )
    r = await client.get("/api/v1/events/?limit=10")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] >= 1
    assert len(body["events"]) >= 1


def test_compat_service_factories():
    from apps.api.routers.compat import _apply, _users
    from services.apply_service.service.service import ApplyServiceLayer
    from services.user_service.service.service import UserServiceLayer

    assert isinstance(_users(), UserServiceLayer)
    assert isinstance(_apply(), ApplyServiceLayer)


# ---------------------------------------------------------------------------
# CareerOSError handler smoke
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_career_os_error_handler():
    class CustomError(CareerOSError):
        code = "CUSTOM"

    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/custom")
    async def custom():
        raise CustomError("custom failure")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/custom")
        assert r.status_code == 400
        assert r.json()["error"]["code"] == "CUSTOM"
