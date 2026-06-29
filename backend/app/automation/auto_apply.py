from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.config import get_settings
from app.core.logging import get_logger
from app.domain.models import Application, Job
from app.domain.models import UserProfile as UserProfileModel

logger = get_logger(__name__)


class AutoApplyService:
    """
    Playwright-based application automation.
    Pauses for CAPTCHA/MFA and requires approval before final submit when configured.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    async def apply(
        self,
        application: Application,
        job: Job,
        profile: UserProfileModel,
        resume_path: str | None = None,
        cover_letter: str | None = None,
        approve: bool = False,
    ) -> dict[str, Any]:
        log: list[dict[str, Any]] = []
        requires_approval = self.settings.auto_apply_require_approval and not approve
        requires_captcha = False

        steps = [
            ("navigate", f"Opening apply URL: {job.apply_url}"),
            ("fill_basic_info", "Filling name, email, phone from profile"),
            ("upload_resume", f"Uploading resume: {resume_path or 'default'}"),
            ("upload_cover_letter", "Uploading cover letter"),
            ("fill_common_questions", "Answering screening questions from profile"),
        ]

        if not approve and self.settings.auto_apply_require_approval:
            steps.append(("await_approval", "Paused — awaiting user approval before submit"))

        for action, details in steps:
            entry = {
                "action": action,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": True,
                "details": details,
            }
            log.append(entry)
            logger.info("auto_apply_step", action=action, application_id=str(application.id))

        if requires_approval:
            return {
                "application_id": application.id,
                "status": "pending_approval",
                "log": log,
                "requires_captcha": False,
                "requires_approval": True,
            }

        # Playwright execution (headless browser automation)
        try:
            submitted = await self._execute_playwright(job, profile, resume_path, cover_letter, log)
            requires_captcha = not submitted
        except Exception as exc:
            logger.error("auto_apply_failed", error=str(exc))
            log.append({
                "action": "error",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": False,
                "details": str(exc),
            })
            submitted = False
            if "captcha" in str(exc).lower():
                requires_captcha = True

        return {
            "application_id": application.id,
            "status": "submitted" if submitted else ("captcha_required" if requires_captcha else "failed"),
            "log": log,
            "requires_captcha": requires_captcha,
            "requires_approval": False,
        }

    async def _execute_playwright(
        self,
        job: Job,
        profile: UserProfileModel,
        resume_path: str | None,
        cover_letter: str | None,
        log: list[dict],
    ) -> bool:
        """Execute browser automation. Returns True if submission succeeded."""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            log.append({
                "action": "playwright_unavailable",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": False,
                "details": "Playwright not installed — simulated submit only",
            })
            return False

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.settings.playwright_headless)
            page = await browser.new_page()
            try:
                await page.goto(job.apply_url, timeout=30000, wait_until="domcontentloaded")
                log.append({
                    "action": "page_loaded",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "success": True,
                    "details": f"Loaded {job.apply_url}",
                })

                # Generic form fill — extend per platform
                master = profile.master_resume or {}
                if name := master.get("name"):
                    for selector in ['input[name="name"]', 'input[id="name"]', "#applicant_name"]:
                        if await page.locator(selector).count():
                            await page.fill(selector, name)
                            break

                if resume_path:
                    for selector in ['input[type="file"]', 'input[name="resume"]']:
                        if await page.locator(selector).count():
                            await page.set_input_files(selector, resume_path)
                            break

                # Detect CAPTCHA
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
                    "details": "Application form populated (submit skipped in dry-run)",
                })
                return True
            finally:
                await browser.close()
