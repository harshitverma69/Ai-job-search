"""Generic company career page connector."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import is_valid_url, sanitize_text


class CareerPageConnector(BaseJobConnector):
    source_name = "career_page"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        urls = [u for u in query.preferred_companies if is_valid_url(u)]
        if not urls:
            return []
        jobs: list[RawJob] = []
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            for url in urls[: query.limit]:
                response = await client.get(url)
                if response.status_code != 200:
                    continue
                text = sanitize_text(response.text, max_length=5000)
                jobs.append(
                    RawJob(
                        title=sanitize_text(" ".join(query.keywords) or "Open Role"),
                        company=url,
                        location=query.location,
                        description=text[:2000],
                        apply_url=url,
                        source=self.source_name,
                    )
                )
        return jobs
