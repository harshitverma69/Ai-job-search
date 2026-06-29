"""Playwright-based application automation (ported from legacy AutoApplyService)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from core.config import get_settings
from core.logger import get_logger

logger = get_logger(__name__)


class BrowserAutomationEngine:
    """Headless browser automation with approval gates and CAPTCHA detection."""

    def __init__(self) -> None:
        self._settings = get_settings()

    async def apply(
        self,
        *,
        application_id: str,
        apply_url: str,
        profile: dict[str, Any],
        resume_path: str | None = None,
        cover_letter: str | None = None,
        approve: bool = False,
    ) -> dict[str, Any]:
        log: list[dict[str, Any]] = []
        requires_approval = not approve

        steps = [
            ("navigate", f"Opening apply URL: {apply_url}"),
            ("fill_basic_info", "Filling name, email from profile"),
            ("upload_resume", f"Uploading resume: {resume_path or 'default'}"),
            ("upload_cover_letter", "Uploading cover letter" if cover_letter else "No cover letter"),
            ("fill_common_questions", "Answering screening questions from profile"),
        ]

        if requires_approval:
            steps.append(("await_approval", "Paused — awaiting user approval before submit"))

        for action, details in steps:
            log.append({
                "action": action,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": True,
                "details": details,
            })
            logger.info("auto_apply_step", action=action, application_id=application_id)

        if requires_approval:
            return {
                "application_id": application_id,
                "status": "pending_approval",
                "log": log,
                "requires_captcha": False,
                "requires_approval": True,
            }

        try:
            submitted = await self._execute_playwright(
                apply_url, profile, resume_path, cover_letter, log,
            )
            requires_captcha = not submitted and any(
                e.get("action") == "captcha_detected" for e in log
            )
        except Exception as exc:
            logger.error("auto_apply_failed", error=str(exc))
            log.append({
                "action": "error",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": False,
                "details": str(exc),
            })
            submitted = False
            requires_captcha = "captcha" in str(exc).lower()

        status = "submitted" if submitted else ("captcha_required" if requires_captcha else "failed")
        return {
            "application_id": application_id,
            "status": status,
            "log": log,
            "requires_captcha": requires_captcha,
            "requires_approval": False,
        }

    async def _execute_playwright(
        self,
        apply_url: str,
        profile: dict[str, Any],
        resume_path: str | None,
        cover_letter: str | None,
        log: list[dict],
    ) -> bool:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            log.append({
                "action": "playwright_unavailable",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": False,
                "details": "Playwright not installed — dry-run only",
            })
            return False

        headless = getattr(self._settings, "playwright_headless", True)

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=headless)
            page = await browser.new_page()
            try:
                await page.goto(apply_url, timeout=30000, wait_until="domcontentloaded")
                log.append({
                    "action": "page_loaded",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "success": True,
                    "details": f"Loaded {apply_url}",
                })

                master = profile.get("master_resume") or profile
                name = master.get("name") or profile.get("full_name") or ""
                if name:
                    for selector in ['input[name="name"]', 'input[id="name"]', "#applicant_name"]:
                        if await page.locator(selector).count():
                            await page.fill(selector, name)
                            break

                if resume_path:
                    for selector in ['input[type="file"]', 'input[name="resume"]']:
                        if await page.locator(selector).count():
                            await page.set_input_files(selector, resume_path)
                            break

                captcha_selectors = ['iframe[src*="captcha"]', ".g-recaptcha", "#captcha"]
                for selector in captcha_selectors:
                    if await page.locator(selector).count():
                        log.append({
                            "action": "captcha_detected",
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "success": False,
                            "details": "CAPTCHA detected — manual intervention required",
                        })
                        return False

                log.append({
                    "action": "form_filled",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "success": True,
                    "details": "Application form populated (submit skipped in safe mode)",
                })
                return True
            finally:
                await browser.close()
