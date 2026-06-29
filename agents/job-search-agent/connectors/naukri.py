"""Naukri job connector — parses public job API when available."""

import httpx

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


class NaukriConnector(BaseJobConnector):
    source_name = "naukri"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        keyword = sanitize_text(" ".join(query.keywords))
        if not keyword:
            return []
        location = sanitize_text(query.location)
        jobs: list[RawJob] = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    "https://www.naukri.com/jobapi/v3/search",
                    params={
                        "keyword": keyword,
                        "location": location,
                        "pageNo": 1,
                        "limit": min(query.limit, 20),
                    },
                    headers={"Accept": "application/json"},
                )
                if response.status_code != 200:
                    return []
                payload = response.json()
        except Exception:
            return []

        for item in payload.get("jobDetails", [])[: query.limit]:
            title = sanitize_text(item.get("title", ""))
            if not title:
                continue
            company = sanitize_text(item.get("companyName", ""))
            job_location = sanitize_text(item.get("placeholders", [{}])[0].get("label", location))
            description = sanitize_text(item.get("jobDescription", item.get("staticUrl", "")), max_length=3000)
            apply_url = sanitize_apply_url(item.get("applyUrl", item.get("staticUrl", "")))
            skills = [sanitize_text(s) for s in item.get("tagsAndSkills", "").split(",") if s.strip()]
            jobs.append(
                RawJob(
                    title=title,
                    company=company,
                    location=job_location,
                    description=description,
                    apply_url=apply_url,
                    skills=skills,
                    source=self.source_name,
                    posted_at=str(item.get("createdDate", "")),
                )
            )
        return jobs
