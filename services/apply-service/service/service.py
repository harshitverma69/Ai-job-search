"""Business logic for apply_service — delegates to ApplyAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner


class ApplyServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def apply(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run("apply", payload, user_id=user_id)
        if result.status == "success":
            return {
                **result.output,
                "user_id": user_id,
                "status": result.output.get("status", "pending"),
                "events": result.events,
            }
        return {"status": "failed", "error": result.error, "events": result.events}

    async def list_applications(self, user_id: str) -> dict[str, Any]:
        return {"applications": [], "count": 0, "user_id": user_id}

    async def get_application(self, user_id: str, application_id: str) -> dict[str, Any]:
        return {"application_id": application_id, "user_id": user_id, "status": "pending"}

    async def update_status(self, payload: dict, user_id: str, application_id: str) -> dict[str, Any]:
        return {
            "application_id": application_id,
            "user_id": user_id,
            "status": payload.get("status", "pending"),
        }
