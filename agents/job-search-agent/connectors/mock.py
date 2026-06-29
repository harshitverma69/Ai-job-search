"""Mock connector returning deterministic jobs for tests and dev."""

from datetime import datetime, timezone

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.schemas import RawJob, SearchQuery


class MockJobConnector(BaseJobConnector):
    source_name = "mock"

    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        keyword = query.keywords[0] if query.keywords else "Software Engineer"
        company = query.preferred_companies[0] if query.preferred_companies else "Acme Corp"
        location = query.location or "Remote"
        now = datetime.now(timezone.utc).isoformat()
        return [
            RawJob(
                title=f"{keyword}",
                company=company,
                location=location,
                description=f"We are hiring a {keyword}. Python, FastAPI, MongoDB required.",
                skills_required=["Python", "FastAPI", "MongoDB"],
                salary_range="$120k - $160k",
                job_type="full-time",
                apply_url="https://example.com/jobs/1",
                source=self.source_name,
                posted_at=now,
            ),
            RawJob(
                title=f"Senior {keyword}",
                company="Globex",
                location=location,
                description="Click here!!! Work from home. Senior backend role.",
                skills_required=["Python", "Docker", "Kubernetes"],
                salary_range="$150k - $190k",
                job_type="full-time",
                apply_url="https://example.com/jobs/2",
                source=self.source_name,
                posted_at=now,
            ),
        ]
