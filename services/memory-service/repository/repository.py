"""Repository layer — DB access only, wraps infrastructure repositories."""

from infrastructure.db.repositories import MemoryEntryRepository


class MemoryEntryRepositoryAdapter:
    """Adapter over infrastructure MemoryEntryRepository — no business logic."""

    def __init__(self, repo: MemoryEntryRepository | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> MemoryEntryRepository:
        if self._repo is None:
            self._repo = MemoryEntryRepository()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)
