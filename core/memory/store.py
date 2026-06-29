from abc import ABC, abstractmethod
from typing import Any

from core.config import get_settings
from core.logger import get_logger

logger = get_logger(__name__)


class MemoryStore(ABC):
    """
    Memory abstraction — implementations: MongoDB + Qdrant + disk.
    Never loads full history into RAM.
    """

    @abstractmethod
    async def save(
        self,
        user_id: str,
        agent: str,
        content: dict[str, Any],
        correlation_id: str | None = None,
    ) -> str:
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def recall_top_k(
        self,
        user_id: str,
        query: str,
        agent: str,
        k: int | None = None,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def archive(self, memory_id: str) -> str:
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def compress_old_entries(self, user_id: str) -> int:
        raise NotImplementedError  # pragma: no cover


class InMemoryMemoryStore(MemoryStore):
    """Scaffolding implementation — swap for MongoMemoryStore in production."""

    def __init__(self) -> None:
        self._store: dict[str, list[dict]] = {}
        self._settings = get_settings()

    async def save(
        self,
        user_id: str,
        agent: str,
        content: dict[str, Any],
        correlation_id: str | None = None,
    ) -> str:
        from uuid import uuid4

        memory_id = str(uuid4())
        entry = {
            "id": memory_id,
            "user_id": user_id,
            "agent": agent,
            "summary": str(content)[:500],
            "correlation_id": correlation_id,
            "archived": False,
        }
        self._store.setdefault(user_id, []).append(entry)
        return memory_id

    async def recall_top_k(
        self,
        user_id: str,
        query: str,
        agent: str,
        k: int | None = None,
    ) -> list[dict[str, Any]]:
        limit = k or self._settings.memory_top_k
        entries = [e for e in self._store.get(user_id, []) if e.get("agent") == agent]
        return entries[-limit:]

    async def archive(self, memory_id: str) -> str:
        return f"archived://{memory_id}"

    async def compress_old_entries(self, user_id: str) -> int:
        entries = self._store.get(user_id, [])
        if len(entries) <= 10:
            return 0
        compressed = len(entries) - 10
        self._store[user_id] = entries[-10:]
        return compressed


_store: MemoryStore | None = None


def get_memory_store() -> MemoryStore:
    global _store
    if _store is None:
        settings = get_settings()
        if settings.mongodb_uri:
            try:
                from core.memory.mongo_store import MongoMemoryStore

                _store = MongoMemoryStore()
            except Exception:
                logger.warning("mongodb_memory_fallback", reason="MongoDB unavailable, using in-process store")
                _store = InMemoryMemoryStore()
        else:
            _store = InMemoryMemoryStore()
    return _store


def set_memory_store(store: MemoryStore) -> None:
    global _store
    _store = store
