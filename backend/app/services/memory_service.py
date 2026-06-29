from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.domain.models import MemoryType
from app.memory.optimized_memory_service import OptimizedMemoryService

logger = get_logger(__name__)


class MemoryService:
    """
    Facade over OptimizedMemoryService.
    Structured data → MongoDB Atlas. Embeddings → local Qdrant. Blobs → disk.
    """

    def __init__(self, session: AsyncSession | None = None) -> None:
        self._session = session
        self._optimized = OptimizedMemoryService()

    async def remember(
        self,
        user_id: UUID,
        memory_type: MemoryType,
        content: dict[str, Any],
        summary: str | None = None,
        job_id: UUID | None = None,
        company: str | None = None,
        resource_id: str | None = None,
    ) -> dict[str, Any]:
        return await self._optimized.remember(
            user_id, memory_type, content, summary, job_id, company, resource_id
        )

    async def recall(
        self,
        user_id: UUID,
        query: str,
        memory_types: list[MemoryType] | None = None,
        company: str | None = None,
        job_id: UUID | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        result = await self._optimized.recall(user_id, query, memory_types, company, job_id)
        return {
            **result,
            "structured_memories": result.get("active_context", []),
            "semantic_matches": [],
        }

    async def get_best_resume_for_job(self, user_id: UUID, job_id: UUID) -> dict | None:
        return await self._optimized.get_best_resume_for_job(user_id, job_id)

    async def persist_resume_version(self, **kwargs) -> dict[str, Any]:
        return await self._optimized.persist_resume_version(**kwargs)

    async def persist_reflection(self, **kwargs) -> dict[str, Any]:
        return await self._optimized.persist_reflection(**kwargs)

    def evict_context(self) -> None:
        self._optimized.evict_context()

    async def close(self) -> None:
        await self._optimized.close()
