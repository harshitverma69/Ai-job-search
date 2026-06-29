"""Repository layer — DB access only, wraps infrastructure repositories."""

from infrastructure.db.repositories import ApplicationRepository


class ApplicationRepositoryAdapter:
    """Adapter over infrastructure ApplicationRepository — no business logic."""

    def __init__(self, repo: ApplicationRepository | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> ApplicationRepository:
        if self._repo is None:
            self._repo = ApplicationRepository()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)
