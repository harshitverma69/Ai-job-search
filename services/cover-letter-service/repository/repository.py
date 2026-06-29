"""Repository layer — DB access only, wraps infrastructure repositories."""

from infrastructure.db.repositories import CoverLetterRepository


class CoverLetterRepositoryAdapter:
    """Adapter over infrastructure CoverLetterRepository — no business logic."""

    def __init__(self, repo: CoverLetterRepository | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> CoverLetterRepository:
        if self._repo is None:
            self._repo = CoverLetterRepository()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)
