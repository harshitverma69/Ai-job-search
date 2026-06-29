"""Coverage tests for BrowserAutomationEngine playwright paths."""

from __future__ import annotations

import builtins
import sys
from types import ModuleType
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.apply_agent.engine.browser import BrowserAutomationEngine


def _install_fake_playwright(mock_cm: AsyncMock) -> None:
    playwright_mod = ModuleType("playwright")
    async_api_mod = ModuleType("playwright.async_api")
    async_api_mod.async_playwright = MagicMock(return_value=mock_cm)
    sys.modules["playwright"] = playwright_mod
    sys.modules["playwright.async_api"] = async_api_mod


def _make_playwright_mocks(*, captcha: bool = False, name_selector: bool = True, file_selector: bool = True):
    mock_page = AsyncMock()
    mock_page.goto = AsyncMock()

    def _make_locator(selector: str):
        loc = MagicMock()

        async def _count() -> int:
            if captcha and any(token in selector for token in ("captcha", "recaptcha")):
                return 1
            if name_selector and selector in ('input[name="name"]', 'input[id="name"]', "#applicant_name"):
                return 1
            if file_selector and selector in ('input[type="file"]', 'input[name="resume"]'):
                return 1
            return 0

        loc.count = _count
        return loc

    mock_page.locator = MagicMock(side_effect=_make_locator)
    mock_page.fill = AsyncMock()
    mock_page.set_input_files = AsyncMock()

    mock_browser = AsyncMock()
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    mock_browser.close = AsyncMock()

    mock_chromium = AsyncMock()
    mock_chromium.launch = AsyncMock(return_value=mock_browser)

    mock_playwright = AsyncMock()
    mock_playwright.chromium = mock_chromium

    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_playwright)
    mock_cm.__aexit__ = AsyncMock(return_value=None)
    return mock_cm, mock_page


@pytest.fixture(autouse=True)
def _patch_playwright_module():
    """Ensure playwright import succeeds unless a test patches builtins.__import__."""
    yield


@pytest.mark.asyncio
async def test_browser_engine_dry_run_without_approval():
    engine = BrowserAutomationEngine()
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane"},
        approve=False,
    )
    assert result["status"] == "pending_approval"
    assert result["requires_approval"] is True


@pytest.mark.asyncio
async def test_browser_engine_playwright_success_path():
    engine = BrowserAutomationEngine()
    mock_cm, mock_page = _make_playwright_mocks()

    _install_fake_playwright(mock_cm)
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane Doe", "master_resume": {"name": "Jane Doe"}},
        resume_path="/tmp/resume.pdf",
        approve=True,
    )

    assert result["status"] == "submitted"
    assert result["requires_approval"] is False
    assert result["requires_captcha"] is False
    mock_page.goto.assert_awaited_once()
    mock_page.fill.assert_awaited()
    mock_page.set_input_files.assert_awaited()


@pytest.mark.asyncio
async def test_browser_engine_captcha_detected():
    engine = BrowserAutomationEngine()
    mock_cm, _ = _make_playwright_mocks(captcha=True)

    _install_fake_playwright(mock_cm)
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane"},
        approve=True,
    )

    assert result["status"] == "captcha_required"
    assert result["requires_captcha"] is True
    assert any(entry.get("action") == "captcha_detected" for entry in result["log"])


@pytest.mark.asyncio
async def test_browser_engine_playwright_import_error():
    engine = BrowserAutomationEngine()
    sys.modules.pop("playwright.async_api", None)
    sys.modules.pop("playwright", None)
    real_import = builtins.__import__

    def _fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "playwright.async_api" or (
            name == "playwright" and fromlist and "async_api" in fromlist
        ):
            raise ImportError("Playwright not installed")
        return real_import(name, globals, locals, fromlist, level)

    with patch("builtins.__import__", side_effect=_fake_import):
        result = await engine.apply(
            application_id="a1",
            apply_url="https://example.com/apply",
            profile={"full_name": "Jane"},
            approve=True,
        )

    assert result["status"] == "failed"
    assert any(entry.get("action") == "playwright_unavailable" for entry in result["log"])


@pytest.mark.asyncio
async def test_browser_engine_exception_with_captcha_message():
    engine = BrowserAutomationEngine()
    mock_cm, mock_page = _make_playwright_mocks()
    mock_page.goto = AsyncMock(side_effect=RuntimeError("CAPTCHA blocked submission"))

    _install_fake_playwright(mock_cm)
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane"},
        approve=True,
    )

    assert result["status"] == "captcha_required"
    assert result["requires_captcha"] is True
    assert any(entry.get("action") == "error" for entry in result["log"])


@pytest.mark.asyncio
async def test_browser_engine_generic_exception_failed():
    engine = BrowserAutomationEngine()
    mock_cm, mock_page = _make_playwright_mocks()
    mock_page.goto = AsyncMock(side_effect=RuntimeError("network timeout"))

    _install_fake_playwright(mock_cm)
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane"},
        approve=True,
    )

    assert result["status"] == "failed"
    assert result["requires_captcha"] is False
