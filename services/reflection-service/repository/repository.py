"""Repository layer — DB access only, wraps infrastructure repositories."""

from infrastructure.db.repositories import ReflectionLogRepository


class ReflectionLogRepositoryAdapter:
    """Adapter over infrastructure ReflectionLogRepository — no business logic."""

    def __init__(self, repo: ReflectionLogRepository | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> ReflectionLogRepository:
        if self._repo is None:
            self._repo = ReflectionLogRepository()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)
