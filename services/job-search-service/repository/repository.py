"""Repository layer — DB access only, wraps infrastructure repositories."""

from infrastructure.db.repositories import JobRepository


class JobRepositoryAdapter:
    """Adapter over infrastructure JobRepository — no business logic."""

    def __init__(self, repo: JobRepository | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> JobRepository:
        if self._repo is None:
            self._repo = JobRepository()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)

    async def list_recent(self, limit: int = 50, skip: int = 0):
        repo = await self._get_repo()
        return await repo.list_recent(limit=limit, skip=skip)
