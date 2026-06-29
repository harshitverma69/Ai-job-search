"""LinkedIn job connector — API/scraping abstraction (real-ready skeleton)."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_text


class LinkedInConnector(BaseJobConnector):
    source_name = "linkedin"
    api_base = "https://api.linkedin.com/v2"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        # Real integration: OAuth + Jobs API. Skeleton returns empty unless configured.
        keyword = sanitize_text(" ".join(query.keywords))
        if not keyword:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Placeholder request shape for future API wiring.
            await client.get(f"{self.api_base}/jobSearch", params={"keywords": keyword})
        return []
