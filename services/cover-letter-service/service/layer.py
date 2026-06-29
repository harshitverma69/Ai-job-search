"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import CoverLetterInputContract, CoverLetterOutputContract
from services.cover_letter_service.repository.repository import CoverLetterRepository


class CoverLetterServiceLayer:
    def __init__(self) -> None:
        self._repo = CoverLetterRepository()

    async def handle(self, body: CoverLetterInputContract) -> CoverLetterOutputContract:
        record = await self._repo.fetch_placeholder(body)
        return CoverLetterOutputContract(**record)
