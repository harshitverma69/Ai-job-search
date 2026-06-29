"""Wellfound (AngelList) job connector — real-ready skeleton."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery


class WellfoundConnector(BaseJobConnector):
    source_name = "wellfound"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        if not query.keywords:
            return []
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.get(
                "https://api.wellfound.com/graphql",
                json={"query": "query Jobs { jobs { title company } }"},
            )
        return []
