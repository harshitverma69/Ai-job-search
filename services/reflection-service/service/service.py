"""Business logic for reflection_service — delegates to ReflectionAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner


class ReflectionServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def run(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run("reflection", payload, user_id=user_id)
        if result.status == "success":
            return {**result.output, "status": "success", "events": result.events}
        return {"status": "failed", "error": result.error, "events": result.events}

    async def get_history(self, user_id: str) -> dict[str, Any]:
        return {"history": [], "user_id": user_id}
