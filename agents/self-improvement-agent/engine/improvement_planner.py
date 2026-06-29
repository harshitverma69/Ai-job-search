"""Generate cross-agent improvement suggestions from memory and reflection."""

from __future__ import annotations

from typing import Any

from core.schemas.memory_types import MemoryType
from agents.self_improvement_agent.engine.memory_manager import StructuredMemoryStore, get_structured_memory_store


class ImprovementPlanner:
    """Maps patterns and failures to actionable suggestions per downstream agent."""

    def __init__(self, store: StructuredMemoryStore | None = None) -> None:
        self._store = store or get_structured_memory_store()

    def generate(
        self,
        user_id: str,
        reflection: dict[str, Any],
        *,
        workflow_result: dict[str, Any] | None = None,
        failure_report: dict[str, Any] | None = None,
        user_feedback: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        analysis = reflection.get("analysis", {})
        patterns = analysis.get("patterns", [])
        causes = analysis.get("causes", [])
        corpus = " ".join(patterns + causes).lower()

        suggestions: dict[str, list[str]] = {
            "cover_letter_agent": self._cover_letter_suggestions(user_id, corpus, user_feedback),
            "browser_automation": self._browser_suggestions(corpus, failure_report, workflow_result),
            "n8n": self._n8n_suggestions(corpus, workflow_result, failure_report),
            "job_search_agent": self._job_search_suggestions(user_id, corpus),
            "resume_agent": self._resume_suggestions(corpus, user_feedback),
        }

        suggestions = {agent: items for agent, items in suggestions.items() if items}

        return {"status": "improvement_plan", "agents": suggestions}

    def _cover_letter_suggestions(
        self,
        user_id: str,
        corpus: str,
        user_feedback: dict[str, Any] | None,
    ) -> list[str]:
        items: list[str] = []
        profiles = self._store.list_by_type(user_id, MemoryType.USER_PROFILE)
        tone = ""
        if profiles:
            tone = profiles[0].content.get("preferences", {}).get("tone", "")

        if tone:
            items.append(f"Default cover letter tone to '{tone}'")
        if "generic" in corpus or (user_feedback and "generic" in (user_feedback.get("message") or "").lower()):
            items.append("Increase ATS keyword density accuracy from job description")
            items.append("Add company-specific personalization signals (product, mission, team)")
        if "concise" in corpus:
            items.append("Shorten cover letter length and reduce repetitive phrasing")
        if not items:
            items.append("Track selected cover letter versions to learn winning patterns")
        return items[:4]

    def _browser_suggestions(
        self,
        corpus: str,
        failure_report: dict[str, Any] | None,
        workflow_result: dict[str, Any] | None,
    ) -> list[str]:
        items: list[str] = []
        reason = (failure_report or {}).get("reason", "").lower()
        issues = " ".join((workflow_result or {}).get("issues", [])).lower()
        combined = f"{corpus} {reason} {issues}"

        if "selector" in combined:
            items.append("Add fallback selector strategy with aria-label and text matchers")
        if "login" in combined or "session" in combined:
            items.append("Introduce session persistence layer with cookie vault")
        if "captcha" in combined:
            items.append("Detect CAPTCHA and pause workflow for manual completion (no bypass)")
        if "timeout" in combined:
            items.append("Add exponential backoff retry logic for page loads")
        if failure_report and failure_report.get("fix_suggestion"):
            fix = failure_report["fix_suggestion"]
            if fix not in items:
                items.append(fix)
        if not items and workflow_result:
            items.append("Log DOM snapshots on apply failures for faster selector updates")
        return items[:4]

    def _n8n_suggestions(
        self,
        corpus: str,
        workflow_result: dict[str, Any] | None,
        failure_report: dict[str, Any] | None,
    ) -> list[str]:
        items: list[str] = []
        workflow = (workflow_result or {}).get("workflow", "")
        issues = (workflow_result or {}).get("issues", [])

        if workflow_result and workflow_result.get("result", "").lower() in {"partial_success", "failure"}:
            items.append("Add retry node for failed submissions with dead-letter queue")
        if "login" in corpus or any("login" in i.lower() for i in issues):
            items.append("Route auth failures to notification workflow instead of silent fail")
        if "captcha" in corpus:
            items.append("Branch CAPTCHA events to approval webhook before resume")
        if failure_report and failure_report.get("component") == "n8n":
            items.append("Add error trigger workflow for operational alerting")
        if workflow == "job_application_pipeline":
            items.append("Split apply step from scrape step for isolated retries")
        if not items:
            items.append("Emit workflow metrics to continuous-improvement schedule")
        return items[:4]

    def _job_search_suggestions(self, user_id: str, corpus: str) -> list[str]:
        items: list[str] = []
        profiles = self._store.list_by_type(user_id, MemoryType.USER_PROFILE)
        if profiles:
            prefs = profiles[0].content.get("preferences", {})
            if prefs.get("location_preference") == "Remote":
                items.append("Filter job search connectors to remote-first sources")
            avoid = prefs.get("avoid", [])
            if avoid:
                items.append(f"Add negative filters for: {', '.join(avoid[:2])}")
        if "rate limit" in corpus:
            items.append("Stagger connector calls and increase cache TTL")
        return items[:3]

    def _resume_suggestions(
        self,
        corpus: str,
        user_feedback: dict[str, Any] | None,
    ) -> list[str]:
        items: list[str] = []
        if user_feedback and "keyword" in (user_feedback.get("message") or "").lower():
            items.append("Tighten ATS keyword promotion from verified profile skills only")
        if "backend" in corpus:
            items.append("Prioritize backend/system design projects in summary section")
        return items[:3]
