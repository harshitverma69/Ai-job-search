"""Greenhouse ATS API connector."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


class GreenhouseConnector(BaseJobConnector):
    source_name = "greenhouse"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        board = query.preferred_companies[0] if query.preferred_companies else ""
        if not board:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs")
            if response.status_code != 200:
                return []
            payload = response.json()
        jobs: list[RawJob] = []
        for item in payload.get("jobs", [])[: query.limit]:
            jobs.append(
                RawJob(
                    title=sanitize_text(item.get("title", "")),
                    company=board,
                    location=sanitize_text(item.get("location", {}).get("name", "")),
                    description=sanitize_text(item.get("content", "")),
                    apply_url=sanitize_apply_url(item.get("absolute_url", "")),
                    source=self.source_name,
                    posted_at=item.get("updated_at"),
                )
            )
        return jobs
