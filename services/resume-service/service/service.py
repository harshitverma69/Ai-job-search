"""Business logic for resume_service — delegates to ResumeAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.events.types import EventType
from core.orchestration.agent_runner import get_agent_runner


class ResumeServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._runner = get_agent_runner()

    async def generate(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run("resume", payload, user_id=user_id)
        if result.status == "success":
            output = result.output
            return {
                "resume_id": output.get("resume_version_id", payload.get("job_id", "")),
                "status": "success",
                "ats_score": output.get("ats_score", 0.0),
                "pdf_url": output.get("resume", {}).get("pdf_url", ""),
                "events": result.events,
            }
        return {
            "resume_id": payload.get("job_id", ""),
            "status": "failed",
            "error": result.error,
            "events": result.events,
        }

    async def list_resumes(self, user_id: str) -> dict[str, Any]:
        return {"resumes": [], "count": 0, "user_id": user_id}

    async def get_resume(self, user_id: str, resume_id: str) -> dict[str, Any]:
        return {"resume_id": resume_id, "user_id": user_id, "content": {}}

    async def optimize(self, payload: dict, user_id: str) -> dict:
        optimize_payload = {**payload, "mode": "OPTIMIZE"}
        result = await self._runner.run("resume", optimize_payload, user_id=user_id)
        if result.status == "success":
            output = result.output
            return {
                "resume_id": output.get("resume_version_id", payload.get("resume_id", "")),
                "optimized": True,
                "ats_score": output.get("ats_score", 0.0),
                "events": result.events,
            }
        return {
            "resume_id": payload.get("resume_id", ""),
            "optimized": False,
            "error": result.error,
            "events": result.events,
        }

    async def export(self, payload: dict, user_id: str) -> dict:
        result = await self._runner.run(
            "resume",
            {**payload, "mode": "GENERATE"},
            user_id=user_id,
        )
        if result.status == "success":
            resume = result.output.get("resume", {})
            fmt = payload.get("format", "pdf")
            url = resume.get("pdf_url") if fmt == "pdf" else resume.get("docx_url", "")
            return {"download_url": url, "format": fmt, "status": "success"}
        return {"download_url": "", "format": payload.get("format", "pdf"), "status": "failed"}
