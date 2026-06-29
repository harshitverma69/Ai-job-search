"""Lever ATS API connector."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


class LeverConnector(BaseJobConnector):
    source_name = "lever"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        company = query.preferred_companies[0] if query.preferred_companies else ""
        if not company:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"https://api.lever.co/v0/postings/{company}")
            if response.status_code != 200:
                return []
            payload = response.json()
        jobs: list[RawJob] = []
        for item in payload[: query.limit]:
            jobs.append(
                RawJob(
                    title=sanitize_text(item.get("text", "")),
                    company=company,
                    location=sanitize_text(
                        ", ".join(item.get("categories", {}).get("location", []) or [])
                    ),
                    description=sanitize_text(item.get("descriptionPlain", "")),
                    apply_url=sanitize_apply_url(item.get("hostedUrl", "")),
                    source=self.source_name,
                    posted_at=item.get("createdAt"),
                )
            )
        return jobs
