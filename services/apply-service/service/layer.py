"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import ApplySubmitInputContract, ApplySubmitOutputContract
from services.apply_service.repository.repository import ApplyRepository


class ApplyServiceLayer:
    def __init__(self) -> None:
        self._repo = ApplyRepository()

    async def handle(self, body: ApplySubmitInputContract) -> ApplySubmitOutputContract:
        record = await self._repo.fetch_placeholder(body)
        return ApplySubmitOutputContract(**record)
