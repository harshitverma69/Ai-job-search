from typing import Any

from app.core.logging import get_logger
from app.memory.disk_archive import DiskArchiveStore
from app.memory.mongodb_store import MongoMemoryStore

logger = get_logger(__name__)


class ReflectionCompressor:
    """Compress old reflections into summaries; archive full reports to disk."""

    def __init__(
        self,
        mongo: MongoMemoryStore,
        disk: DiskArchiveStore,
        compress_after_count: int = 10,
    ) -> None:
        self.mongo = mongo
        self.disk = disk
        self.compress_after = compress_after_count

    async def maybe_compress(self, user_id: str) -> list[dict]:
        count = await self.mongo.count_reflections(user_id)
        if count <= self.compress_after:
            return []

        old = await self.mongo.get_old_reflections(user_id, keep=self.compress_after)
        compressed = []
        for reflection in old:
            if reflection.get("compressed"):
                continue
            summary = self._compress(reflection)
            disk_path = await self.disk.archive_reflection(
                user_id, str(reflection["_id"]), reflection
            )
            await self.mongo.update_reflection(str(reflection["_id"]), {
                "compressed": True,
                "summary": summary,
                "disk_path": disk_path,
                "findings": [],
                "improvements": [],
                "questions": {},
            })
            compressed.append({"id": reflection["_id"], "summary": summary, "disk_path": disk_path})
            logger.info("reflection_compressed", id=reflection["_id"])
        return compressed

    def _compress(self, reflection: dict[str, Any]) -> str:
        task = reflection.get("task_type", "task")
        findings = reflection.get("findings", [])
        improvements = reflection.get("improvements", [])
        score_b = reflection.get("score_before")
        score_a = reflection.get("score_after")
        parts = [f"Reflection on {task}."]
        if score_b is not None and score_a is not None:
            parts.append(f"Score: {score_b} → {score_a}.")
        if findings:
            parts.append(f"Key finding: {findings[0]}")
        if improvements:
            parts.append(f"Improvement: {improvements[0]}")
        return " ".join(parts)[:500]
