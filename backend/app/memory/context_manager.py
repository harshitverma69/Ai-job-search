from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class MemoryContextManager:
    """
    Manages active generation context in RAM.
    Loads only top-k relevant memories; enforces max context size; evicts after use.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.top_k = settings.memory_top_k
        self.max_chars = settings.max_active_context_chars
        self._active: list[dict[str, Any]] = []
        self._char_count = 0

    @property
    def active_count(self) -> int:
        return len(self._active)

    @property
    def char_count(self) -> int:
        return self._char_count

    def load_top_k(self, candidates: list[dict[str, Any]], scores: list[float] | None = None) -> list[dict]:
        """Select top-k by score and load into bounded active context."""
        self.evict_all()
        if scores and len(scores) == len(candidates):
            ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
            selected = [c for c, _ in ranked[: self.top_k]]
        else:
            selected = candidates[: self.top_k]

        loaded = []
        for item in selected:
            if not self._can_fit(item):
                logger.info("context_limit_reached", max_chars=self.max_chars)
                break
            summary_item = self._to_summary_only(item)
            self._active.append(summary_item)
            self._char_count += self._item_size(summary_item)
            loaded.append(summary_item)
        return loaded

    def get_active_context(self) -> list[dict[str, Any]]:
        return list(self._active)

    def evict_all(self) -> None:
        if self._active:
            logger.info("memory_context_evicted", items=len(self._active), chars=self._char_count)
        self._active.clear()
        self._char_count = 0

    def evict_oldest(self, count: int = 1) -> None:
        for _ in range(min(count, len(self._active))):
            removed = self._active.pop(0)
            self._char_count -= self._item_size(removed)

    def _can_fit(self, item: dict) -> bool:
        return self._char_count + self._item_size(item) <= self.max_chars

    def _item_size(self, item: dict) -> int:
        return len(str(item))

    def _to_summary_only(self, item: dict) -> dict:
        """Strip heavy content — keep summary + disk pointer for lazy load."""
        return {
            "id": item.get("id") or item.get("_id"),
            "memory_type": item.get("memory_type") or item.get("type"),
            "summary": item.get("summary", "")[:500],
            "company": item.get("company"),
            "disk_path": item.get("disk_path"),
            "score": item.get("score") or item.get("relevance_score"),
            "content_preview": str(item.get("content", ""))[:200] if item.get("content") else None,
        }

    def build_context_prompt(self) -> str:
        if not self._active:
            return ""
        lines = ["Relevant prior memories (summaries only):"]
        for i, m in enumerate(self._active, 1):
            lines.append(f"{i}. [{m.get('memory_type')}] {m.get('summary', '')}")
        return "\n".join(lines)
