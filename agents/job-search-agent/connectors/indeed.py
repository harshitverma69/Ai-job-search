"""Indeed job connector — uses publisher API when INDEED_PUBLISHER is configured."""

import httpx

from core.config import get_settings

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


class IndeedConnector(BaseJobConnector):
    source_name = "indeed"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        keyword = sanitize_text(" ".join(query.keywords))
        location = sanitize_text(query.location)
        publisher = get_settings().indeed_publisher.strip()
        if not keyword or not publisher:
            return []

        jobs: list[RawJob] = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    "https://api.indeed.com/ads/apisearch",
                    params={
                        "publisher": publisher,
                        "q": keyword,
                        "l": location,
                        "format": "json",
                        "limit": min(query.limit, 25),
                        "v": "2",
                    },
                )
                if response.status_code != 200:
                    return []
                payload = response.json()
        except Exception:
            return []

        for item in payload.get("results", [])[: query.limit]:
            title = sanitize_text(item.get("jobtitle", ""))
            if not title:
                continue
            jobs.append(
                RawJob(
                    title=title,
                    company=sanitize_text(item.get("company", "")),
                    location=sanitize_text(item.get("formattedLocation", location)),
                    description=sanitize_text(item.get("snippet", ""), max_length=2000),
                    apply_url=sanitize_apply_url(item.get("url", "")),
                    source=self.source_name,
                    posted_at=str(item.get("date", "")),
                )
            )
        return jobs
