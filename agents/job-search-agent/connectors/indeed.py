"""Indeed job connector — real-ready skeleton."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_text


class IndeedConnector(BaseJobConnector):
    source_name = "indeed"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        keyword = sanitize_text(" ".join(query.keywords))
        location = sanitize_text(query.location)
        if not keyword:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.get(
                "https://api.indeed.com/ads/apisearch",
                params={"q": keyword, "l": location, "format": "json"},
            )
        return []
