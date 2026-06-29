"""Unit tests for auth service layer."""

import pytest

from services.auth_service.service.service import AuthServiceLayer


@pytest.mark.asyncio
async def test_register_returns_jwt():
    svc = AuthServiceLayer()
    result = await svc.register({"email": "user@example.com", "password": "secret123"})
    assert "access_token" in result
    assert result["token_type"] == "bearer"
    assert result["user_id"]


@pytest.mark.asyncio
async def test_login_returns_jwt():
    svc = AuthServiceLayer()
    result = await svc.login({"email": "user@example.com", "password": "secret123"})
    assert "access_token" in result
