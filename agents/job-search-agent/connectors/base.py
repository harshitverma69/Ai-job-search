"""Base connector interface for job sources."""

from abc import ABC, abstractmethod

from agents.job_search_agent.schemas import RawJob, SearchQuery


class BaseJobConnector(ABC):
    source_name: str = "unknown"
    max_retries: int = 3

    @abstractmethod
    async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
        """Fetch raw jobs from the external source."""

    async def search_jobs_with_retry(self, query: SearchQuery) -> list[RawJob]:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return await self.search_jobs(query)
            except Exception as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
        assert last_error is not None
        raise last_error
