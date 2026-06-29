"""Business logic for job_search_service — delegates to JobSearchAgent via AgentRunner."""

from typing import Any

from core.base.service import BaseService
from core.orchestration.agent_runner import get_agent_runner
from services.job_search_service.mapper import document_to_dict, to_list_response
from services.job_search_service.repository.repository import JobRepositoryAdapter
from services.job_search_service.schema import JobSearchRequest
from services.job_search_service.validator import validate_request


class JobSearchServiceLayer(BaseService):
    def __init__(self, repository: JobRepositoryAdapter | None = None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository or JobRepositoryAdapter()
        self._runner = get_agent_runner()

    async def _safe_list(self, limit: int = 50) -> list:
        try:
            return await self._repository.list_recent(limit=limit)
        except Exception:
            return []

    async def list_jobs(self) -> dict[str, Any]:
        jobs = await self._safe_list(limit=50)
        return to_list_response(jobs, key="jobs")

    async def search_jobs(self, payload: dict) -> dict[str, Any]:
        criteria = validate_request(JobSearchRequest, payload)
        search_payload = {
            "keywords": criteria.titles,
            "location": criteria.locations[0] if criteria.locations else "",
            "limit": criteria.limit,
            "use_mock_connectors": payload.get("use_mock_connectors", True),
        }
        result = await self._runner.run("job_search", search_payload, user_id="system")
        if result.status == "success":
            output = result.output
            job_ids = output.get("job_ids") or []
            jobs = output.get("jobs") or []
            return {
                "job_ids": job_ids,
                "count": output.get("count", len(job_ids)),
                "jobs": jobs,
                "status": "success",
                "events": result.events,
            }
        return {
            "job_ids": [],
            "count": 0,
            "status": "failed",
            "error": result.error,
            "events": result.events,
        }

    async def get_job(self, job_id: str) -> dict[str, Any]:
        try:
            doc = await self._repository.find_by_id(job_id)
        except Exception:
            doc = None
        if doc is None:
            return {"job_id": job_id, "title": "", "company": "", "location": ""}
        data = document_to_dict(doc)
        return {
            "job_id": job_id,
            "title": data.get("title", ""),
            "company": data.get("company", ""),
            "location": data.get("location", ""),
        }

    async def sync_jobs(self, payload: dict, user_id: str) -> dict[str, Any]:
        search_payload = {
            "sources": payload.get("sources", ["greenhouse", "indeed", "naukri"]),
            "keywords": payload.get("keywords", ["software engineer"]),
            "use_mock_connectors": payload.get("use_mock_connectors", True),
            "limit": payload.get("limit", 50),
        }
        result = await self._runner.run("job_search", search_payload, user_id=user_id)
        if result.status == "success":
            count = result.output.get("count", 0)
            return {"synced_count": count, "status": "success", "triggered_by": user_id}
        return {"synced_count": 0, "status": "failed", "triggered_by": user_id, "error": result.error}
