"""Ashby ATS API connector."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


class AshbyConnector(BaseJobConnector):
    source_name = "ashby"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        org = query.preferred_companies[0] if query.preferred_companies else ""
        if not org:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://api.ashbyhq.com/posting-api/job-board/list",
                json={"organizationHostedJobsPageName": org},
            )
            if response.status_code != 200:
                return []
            payload = response.json()
        jobs: list[RawJob] = []
        for item in payload.get("jobs", [])[: query.limit]:
            jobs.append(
                RawJob(
                    title=sanitize_text(item.get("title", "")),
                    company=org,
                    location=sanitize_text(item.get("location", "")),
                    description=sanitize_text(item.get("descriptionPlain", "")),
                    apply_url=sanitize_apply_url(item.get("jobUrl", "")),
                    source=self.source_name,
                    posted_at=item.get("publishedAt"),
                )
            )
        return jobs
