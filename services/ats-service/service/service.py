"""Business logic for ats_service — delegates to ATSAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner


class AtsServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def score(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run("ats", payload, user_id=user_id)
        if result.status == "success":
            return {
                "score": result.output.get("score", 0.0),
                "missing_keywords": result.output.get("missing_keywords", []),
                "matched_keywords": result.output.get("matched_keywords", []),
                "passed": result.output.get("passed", False),
                "status": "success",
                "events": result.events,
            }
        return {
            "score": 0.0,
            "missing_keywords": [],
            "status": "failed",
            "error": result.error,
            "events": result.events,
        }

    async def improve(self, payload: dict, user_id: str) -> dict:
        improve_payload = {
            **payload,
            "mode": "ITERATE",
            "job_id": payload.get("job_id", ""),
        }
        result = await self._runner.run("resume", improve_payload, user_id=user_id)
        if result.status == "success":
            return {
                "resume_id": result.output.get("resume_version_id", payload.get("resume_id", "")),
                "improved_score": result.output.get("ats_score", 0.0),
                "suggestions": result.output.get("ats_analysis", {}).get("suggestions", []),
                "status": "success",
                "events": result.events,
            }
        return {
            "resume_id": payload.get("resume_id", ""),
            "improved_score": 0.0,
            "suggestions": [],
            "status": "failed",
            "error": result.error,
            "events": result.events,
        }

    async def get_history(self, user_id: str, resume_id: str) -> dict[str, Any]:
        return {"resume_id": resume_id, "scores": [], "user_id": user_id}
