"""Four-step reflection engine for post-task analysis."""

from __future__ import annotations

from typing import Any

from core.schemas.memory_types import MemoryType, OutcomeStatus
from agents.self_improvement_agent.engine.memory_manager import StructuredMemoryStore, get_structured_memory_store


class ReflectionEngine:
    """
    STEP 1: What happened?
    STEP 2: Why did it happen?
    STEP 3: What pattern is emerging?
    STEP 4: What should be improved?
    """

    FAILURE_REASON_HINTS: dict[str, str] = {
        "login": "authentication or session issue",
        "captcha": "anti-bot protection blocked automation",
        "selector": "DOM selector mismatch on job portal",
        "timeout": "network or page load timeout",
        "rate limit": "source throttling or rate limiting",
    }

    def __init__(self, store: StructuredMemoryStore | None = None) -> None:
        self._store = store or get_structured_memory_store()

    def analyze(
        self,
        user_id: str,
        *,
        interaction_log: dict[str, Any] | None = None,
        workflow_result: dict[str, Any] | None = None,
        user_feedback: dict[str, Any] | None = None,
        failure_report: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        outcome = self._classify_outcome(interaction_log, workflow_result, failure_report)
        causes = self._identify_causes(interaction_log, workflow_result, failure_report, user_feedback)
        patterns = self._detect_patterns(user_id, outcome, causes, workflow_result, failure_report)
        improvements = self._derive_improvements(patterns, failure_report, user_feedback)

        summary = self._build_summary(outcome, causes, workflow_result, failure_report)
        insights = self._build_insights(outcome, causes, patterns, user_id)

        return {
            "status": "reflected",
            "summary": summary,
            "insights": insights,
            "analysis": {
                "outcome": outcome,
                "causes": causes,
                "patterns": patterns,
                "improvements": improvements,
            },
        }

    def _classify_outcome(
        self,
        interaction_log: dict[str, Any] | None,
        workflow_result: dict[str, Any] | None,
        failure_report: dict[str, Any] | None,
    ) -> OutcomeStatus:
        if failure_report:
            return OutcomeStatus.FAILURE

        if workflow_result:
            raw = (workflow_result.get("result") or "").lower().replace(" ", "_")
            try:
                return OutcomeStatus(raw)
            except ValueError:
                if workflow_result.get("issues"):
                    return OutcomeStatus.PARTIAL_SUCCESS
                return OutcomeStatus.SUCCESS

        if interaction_log:
            raw = (interaction_log.get("execution_result") or "").lower().replace(" ", "_")
            try:
                return OutcomeStatus(raw)
            except ValueError:
                return OutcomeStatus.SUCCESS

        return OutcomeStatus.SUCCESS

    def _identify_causes(
        self,
        interaction_log: dict[str, Any] | None,
        workflow_result: dict[str, Any] | None,
        failure_report: dict[str, Any] | None,
        user_feedback: dict[str, Any] | None,
    ) -> list[str]:
        causes: list[str] = []

        if user_feedback and user_feedback.get("sentiment") in {"negative", "correction"}:
            causes.append("user input or preference mismatch")

        if failure_report:
            reason = (failure_report.get("reason") or "").lower()
            component = failure_report.get("component", "system")
            causes.append(f"{component} failure: {failure_report.get('reason', 'unknown')}")
            for hint, label in self.FAILURE_REASON_HINTS.items():
                if hint in reason:
                    causes.append(label)

        if workflow_result:
            for issue in workflow_result.get("issues", []):
                issue_lower = issue.lower()
                causes.append(issue)
                for hint, label in self.FAILURE_REASON_HINTS.items():
                    if hint in issue_lower and label not in causes:
                        causes.append(label)

        if interaction_log:
            agent = interaction_log.get("agent_name", "")
            result = (interaction_log.get("execution_result") or "").lower()
            if result in {"failure", "partial_success"}:
                causes.append(f"{agent or 'agent'} execution did not fully succeed")

        return causes[:8]

    def _detect_patterns(
        self,
        user_id: str,
        outcome: OutcomeStatus,
        causes: list[str],
        workflow_result: dict[str, Any] | None,
        failure_report: dict[str, Any] | None,
    ) -> list[str]:
        patterns: list[str] = []

        failures = [
            memory.content
            for memory in self._store.list_by_type(user_id, MemoryType.FAILURE)
        ]
        repeated = [f for f in failures if f.get("occurrence_count", 1) >= 2]
        for failure in repeated[:3]:
            patterns.append(
                f"Repeated failure in {failure.get('component')}: {failure.get('reason')}"
            )

        profiles = self._store.list_by_type(user_id, MemoryType.USER_PROFILE)
        if profiles:
            prefs = profiles[0].content.get("preferences", {})
            if prefs.get("location_preference"):
                patterns.append(f"User prefers {prefs['location_preference']} roles")
            if prefs.get("job_roles"):
                patterns.append(f"User targets {', '.join(prefs['job_roles'])}")

        behaviors = self._store.list_by_type(user_id, MemoryType.BEHAVIOR)
        for behavior in behaviors[:2]:
            patterns.append(behavior.content.get("pattern", ""))

        if outcome == OutcomeStatus.PARTIAL_SUCCESS and workflow_result:
            patterns.append(f"{workflow_result.get('workflow', 'workflow')} often ends partially successful")

        if failure_report and any("captcha" in c.lower() for c in causes):
            patterns.append("CAPTCHA blocks automation on target portal")

        return [p for p in patterns if p][:6]

    def _derive_improvements(
        self,
        patterns: list[str],
        failure_report: dict[str, Any] | None,
        user_feedback: dict[str, Any] | None,
    ) -> list[str]:
        improvements: list[str] = []
        joined = " ".join(patterns).lower()

        if "selector" in joined or (failure_report and "selector" in (failure_report.get("reason") or "").lower()):
            improvements.append("Use adaptive DOM selector strategy with fallbacks")

        if "login" in joined or "session" in joined:
            improvements.append("Introduce session persistence and re-auth recovery")

        if "captcha" in joined:
            improvements.append("Route CAPTCHA cases to manual approval instead of retry loops")

        if user_feedback and "generic" in (user_feedback.get("message") or "").lower():
            improvements.append("Increase personalization signals in generated content")

        if "concise" in joined:
            improvements.append("Default to shorter agent responses unless detail is requested")

        if failure_report and failure_report.get("fix_suggestion"):
            improvements.append(failure_report["fix_suggestion"])

        return improvements[:6]

    def _build_summary(
        self,
        outcome: OutcomeStatus,
        causes: list[str],
        workflow_result: dict[str, Any] | None,
        failure_report: dict[str, Any] | None,
    ) -> str:
        if failure_report:
            return (
                f"{failure_report.get('component', 'System')} failed due to "
                f"{failure_report.get('reason', 'unknown reason')} — impact: "
                f"{failure_report.get('impact', 'unknown')}"
            )

        if workflow_result:
            workflow = workflow_result.get("workflow", "Workflow")
            if outcome == OutcomeStatus.SUCCESS:
                return f"{workflow} completed successfully"
            issue_text = ", ".join(workflow_result.get("issues", [])[:2]) or "unknown issues"
            return f"{workflow} {outcome.value.replace('_', ' ')} due to {issue_text}"

        if causes:
            return f"Task ended with {outcome.value.replace('_', ' ')} — primary cause: {causes[0]}"
        return f"Task completed with outcome: {outcome.value.replace('_', ' ')}"

    def _build_insights(
        self,
        outcome: OutcomeStatus,
        causes: list[str],
        patterns: list[str],
        user_id: str,
    ) -> list[str]:
        insights: list[str] = []
        insights.extend(patterns[:3])
        if outcome != OutcomeStatus.SUCCESS and causes:
            insights.append(causes[0])

        skill_memories = self._store.list_by_type(user_id, MemoryType.SKILL)
        if skill_memories:
            skills = skill_memories[0].content.get("skills", [])[:4]
            if skills:
                insights.append(f"Strong skill signals: {', '.join(skills)}")

        return list(dict.fromkeys(insights))[:6]
