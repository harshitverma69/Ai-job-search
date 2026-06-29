"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import ResumeGenerateInputContract, ResumeGenerateOutputContract
from services.resume_service.repository.repository import ResumeRepository


class ResumeServiceLayer:
    def __init__(self) -> None:
        self._repo = ResumeRepository()

    async def handle(self, body: ResumeGenerateInputContract) -> ResumeGenerateOutputContract:
        record = await self._repo.fetch_placeholder(body)
        return ResumeGenerateOutputContract(**record)
