"""Business logic for memory_service — delegates to MemoryAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner


class MemoryServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def store(self, payload: dict, user_id: str) -> dict:
        from core.memory.integration import MemoryIntegration

        integration = MemoryIntegration()
        memory_id = await integration.persist_after_execution(
            user_id=user_id,
            agent=payload.get("agent", "user"),
            output=payload.get("data") or payload,
        )
        return {"memory_id": memory_id, "status": "stored"}

    async def search(self, user_id: str, query: str = "", limit: int = 10) -> dict:
        result = await self._runner.run(
            "memory",
            {"query": query, "limit": limit},
            user_id=user_id,
        )
        if result.status == "success":
            return {
                "entries": result.output.get("entries", []),
                "count": len(result.output.get("entries", [])),
                "status": "success",
            }
        return {"entries": [], "count": 0, "status": "failed", "error": result.error}

    async def reflect(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run(
            "reflection",
            payload,
            user_id=user_id,
        )
        if result.status == "success":
            return {**result.output, "status": "success", "events": result.events}
        return {"status": "failed", "error": result.error, "events": result.events}
