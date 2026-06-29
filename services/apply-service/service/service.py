"""Business logic for apply_service — application tracking + ApplyAgent."""

from typing import Any
from uuid import uuid4

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner
from services.apply_service.adapters.application_store import ApplicationStore


class ApplyServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()
        self._store = ApplicationStore()

    async def apply(self, payload: dict, user_id: str) -> dict:
        application_id = payload.get("application_id") or str(uuid4())
        agent_payload = {
            "application_id": application_id,
            "approve": bool(payload.get("approve", False)),
            "apply_url": payload.get("apply_url", ""),
            "job_id": payload.get("job_id", ""),
            "resume_path": payload.get("resume_path"),
            "cover_letter": payload.get("cover_letter"),
            "profile": payload.get("profile", {}),
        }
        result = await self._runner.run("apply", agent_payload, user_id=user_id)
        record = self._store.create(user_id, {
            **payload,
            "application_id": application_id,
            "status": result.output.get("status", "saved") if result.status == "success" else "failed",
        })
        if result.status == "success":
            return {**record, **result.output, "events": result.events}
        return {**record, "status": "failed", "error": result.error, "events": result.events}

    async def create_application(self, payload: dict, user_id: str) -> dict:
        """Legacy-compatible save/create (no browser automation)."""
        return self._store.create(user_id, payload)

    async def list_applications(self, user_id: str) -> list[dict[str, Any]]:
        return self._store.list_for_user(user_id)

    async def get_application(self, user_id: str, application_id: str) -> dict[str, Any]:
        app = self._store.get(user_id, application_id)
        return app or {"application_id": application_id, "status": "not_found"}

    async def update_status(self, payload: dict, user_id: str, application_id: str) -> dict[str, Any]:
        app = self._store.update_status(user_id, application_id, payload.get("status", "saved"))
        return app or {"application_id": application_id, "status": payload.get("status")}

    async def analytics(self, user_id: str) -> dict[str, Any]:
        return self._store.analytics(user_id)
