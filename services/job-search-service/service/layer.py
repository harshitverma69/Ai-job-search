"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import JobSearchInputContract, JobSearchOutputContract
from services.job_search_service.repository.repository import JobRepository


class JobSearchServiceLayer:
    def __init__(self) -> None:
        self._repo = JobRepository()

    async def handle(self, body: JobSearchInputContract) -> JobSearchOutputContract:
        record = await self._repo.fetch_placeholder(body)
        return JobSearchOutputContract(**record)
