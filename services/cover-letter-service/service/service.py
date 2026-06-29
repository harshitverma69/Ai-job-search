"""Business logic for cover_letter_service — delegates to CoverLetterAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner


class CoverLetterServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def generate(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run("cover_letter", payload, user_id=user_id)
        if result.status == "success":
            return {
                "cover_letter_id": result.output.get("cover_letter_id", ""),
                "selected_version": result.output.get("selected_version", 0),
                "total_score": result.output.get("total_score", 0.0),
                "content": result.output.get("content", ""),
                "all_versions": result.output.get("all_versions", []),
                "status": "success",
                "events": result.events,
            }
        return {"status": "failed", "error": result.error, "events": result.events}

    async def get_cover_letter(self, user_id: str, cover_letter_id: str) -> dict[str, Any]:
        return {"cover_letter_id": cover_letter_id, "user_id": user_id, "content": ""}

    async def regenerate(self, payload: dict, user_id: str) -> dict:
        return await self.generate(payload, user_id=user_id)
