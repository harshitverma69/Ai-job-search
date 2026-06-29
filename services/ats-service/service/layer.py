"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import ATSScoreInputContract, ATSScoreOutputContract
from services.ats_service.repository.repository import ATSRepository


class ATSServiceLayer:
    def __init__(self) -> None:
        self._repo = ATSRepository()

    async def handle(self, body: ATSScoreInputContract) -> ATSScoreOutputContract:
        record = await self._repo.fetch_placeholder(body)
        return ATSScoreOutputContract(**record)
