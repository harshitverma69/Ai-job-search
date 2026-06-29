from typing import Any
from uuid import UUID

from app.ai.tracking import LangfuseTracker
from app.core.config import get_settings
from app.core.logging import get_logger
from app.domain.models import MemoryType
from app.memory.context_manager import MemoryContextManager
from app.memory.disk_archive import DiskArchiveStore
from app.memory.mongodb_store import MongoMemoryStore
from app.memory.reflection_compressor import ReflectionCompressor
from app.services.vector_store import VectorStore

logger = get_logger(__name__)


class OptimizedMemoryService:
    """
    Disk-backed memory with MongoDB Atlas structured index + local Qdrant embeddings.
    Never keeps historical data in RAM — lazy loads top-k only during generation.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.mongo = MongoMemoryStore()
        self.disk = DiskArchiveStore()
        self.context = MemoryContextManager()
        self.compressor = ReflectionCompressor(
            self.mongo, self.disk, settings.reflection_compress_after_count
        )
        self._vector_store: VectorStore | None = None
        self._connected = False

    @property
    def vector_store(self) -> VectorStore:
        if self._vector_store is None:
            settings = get_settings()
            self._vector_store = VectorStore(collection=settings.qdrant_embeddings_collection)
        return self._vector_store

    async def _ensure_connected(self) -> None:
        if not self._connected:
            await self.mongo.connect()
            self._connected = True

    async def close(self) -> None:
        self.context.evict_all()
        await self.mongo.close()
        self._connected = False

    async def remember(
        self,
        user_id: UUID,
        memory_type: MemoryType,
        content: dict[str, Any],
        summary: str | None = None,
        job_id: UUID | None = None,
        company: str | None = None,
        resource_id: str | None = None,
        disk_path: str | None = None,
    ) -> dict[str, Any]:
        await self._ensure_connected()
        uid = str(user_id)
        text = summary or _content_to_text(content)

        memory_id = resource_id or f"{memory_type.value}-{uid[:8]}"
        if not disk_path and len(str(content)) > 500:
            disk_path = await self.disk.archive_memory_blob(uid, memory_id, content)

        vector_id = None
        try:
            embedding = await LangfuseTracker.embed(text)
            vector_id = f"{uid}-{memory_id}"
            self.vector_store.upsert_job(vector_id, embedding, {
                "user_id": uid,
                "memory_type": memory_type.value,
                "company": company,
                "summary": text[:500],
                "mongo_id": memory_id,
                "disk_path": disk_path,
            })
        except Exception as exc:
            logger.warning("embedding_store_failed", error=str(exc))

        mongo_id = await self.mongo.insert_memory({
            "_id": memory_id,
            "user_id": uid,
            "memory_type": memory_type.value,
            "summary": text[:500],
            "job_id": str(job_id) if job_id else None,
            "company": company,
            "disk_path": disk_path,
            "vector_id": vector_id,
            "content_in_ram": False,
        })
        return {"id": mongo_id, "memory_type": memory_type.value, "disk_path": disk_path, "vector_id": vector_id}

    async def recall(
        self,
        user_id: UUID,
        query: str,
        memory_types: list[MemoryType] | None = None,
        company: str | None = None,
        job_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Load only top-k relevant memory summaries into active context — not full history."""
        await self._ensure_connected()
        settings = get_settings()
        uid = str(user_id)
        type_values = [t.value for t in memory_types] if memory_types else None

        semantic_scores: list[float] = []
        semantic_ids: list[str] = []
        try:
            embedding = await LangfuseTracker.embed(query)
            semantic = self.vector_store.search_similar(embedding, limit=settings.memory_top_k * 2)
            semantic_scores = [s.get("score", 0) for s in semantic]
            semantic_ids = [str(s.get("mongo_id", s.get("id", ""))) for s in semantic]
        except Exception as exc:
            logger.warning("semantic_recall_failed", error=str(exc))
            semantic = []

        structured = await self.mongo.query_memories(
            user_id=uid,
            memory_types=type_values,
            company=company,
            job_id=str(job_id) if job_id else None,
            limit=settings.memory_top_k * 2,
        )

        candidates = []
        scores = []
        seen = set()
        for i, s in enumerate(semantic):
            mid = semantic_ids[i] if i < len(semantic_ids) else None
            if mid and mid not in seen:
                candidates.append({**s, "memory_type": s.get("memory_type"), "summary": s.get("summary", "")})
                scores.append(semantic_scores[i] if i < len(semantic_scores) else 0.5)
                seen.add(mid)

        for doc in structured:
            did = doc.get("_id")
            if did not in seen:
                candidates.append({
                    "id": did,
                    "memory_type": doc.get("memory_type"),
                    "summary": doc.get("summary"),
                    "disk_path": doc.get("disk_path"),
                    "company": doc.get("company"),
                })
                scores.append(0.6)
                seen.add(did)

        loaded = self.context.load_top_k(candidates, scores if scores else None)
        await self.compressor.maybe_compress(uid)

        return {
            "active_context": loaded,
            "context_prompt": self.context.build_context_prompt(),
            "top_k_loaded": len(loaded),
            "has_prior_work": len(candidates) > 0,
            "context_chars": self.context.char_count,
            "max_context_chars": settings.max_active_context_chars,
        }

    async def lazy_load_content(self, disk_path: str) -> dict[str, Any]:
        """Load full content from disk on demand — not kept in RAM after use."""
        data = await self.disk.load_resume(disk_path)
        return data.get("content", data)

    async def persist_resume_version(
        self,
        user_id: UUID,
        job_id: UUID,
        version_number: int,
        content: dict[str, Any],
        ats_score: float,
        changelog: list[str],
        improvement_delta: float | None = None,
        is_final: bool = False,
    ) -> dict[str, Any]:
        """Archive resume to disk + metadata to MongoDB. Does not retain content in RAM."""
        await self._ensure_connected()
        uid, jid = str(user_id), str(job_id)
        metadata = {
            "ats_score": ats_score,
            "changelog": changelog,
            "improvement_delta": improvement_delta,
            "is_final": is_final,
        }
        disk_path = await self.disk.archive_resume(uid, jid, version_number, content, metadata)

        version_id = await self.mongo.insert_resume_version({
            "user_id": uid,
            "job_id": jid,
            "version_number": version_number,
            "ats_score": ats_score,
            "disk_path": disk_path,
            "changelog": changelog,
            "improvement_delta": improvement_delta,
            "is_final": is_final,
            "archived": True,
            "content_in_ram": False,
        })

        await self.remember(
            user_id=user_id,
            memory_type=MemoryType.RESUME_VERSION,
            content={"version": version_number, "ats_score": ats_score},
            summary=f"Resume v{version_number} ATS {ats_score} — archived to disk",
            job_id=job_id,
            resource_id=version_id,
            disk_path=disk_path,
        )

        settings = get_settings()
        await self._archive_old_versions(uid, jid, keep=settings.resume_archive_keep_in_mongo)
        return {"version_id": version_id, "disk_path": disk_path, "version_number": version_number}

    async def _archive_old_versions(self, user_id: str, job_id: str, keep: int) -> None:
        versions = await self.mongo.get_resume_versions_meta(user_id, job_id, limit=200)
        if len(versions) <= keep:
            return
        for v in versions[keep:]:
            if not v.get("archived"):
                await self.mongo.update_resume_version(str(v["_id"]), {"archived": True})

    async def get_best_resume_for_job(self, user_id: UUID, job_id: UUID) -> dict | None:
        await self._ensure_connected()
        uid, jid = str(user_id), str(job_id)
        meta = await self.mongo.get_best_resume_meta(uid, jid)
        if meta and meta.get("disk_path"):
            data = await self.disk.load_resume(meta["disk_path"])
            return {
                "version_number": meta.get("version_number", data.get("version", 0)),
                "content": data["content"],
                "ats_score": meta.get("ats_score") or (data.get("metadata") or {}).get("ats_score"),
                "changelog": meta.get("changelog") or (data.get("metadata") or {}).get("changelog", []),
                "disk_path": meta["disk_path"],
            }
        return await self.disk.load_best_resume_metadata(uid, jid)

    async def persist_reflection(
        self,
        user_id: UUID,
        report_data: dict[str, Any],
        job_id: UUID | None = None,
        company: str | None = None,
    ) -> dict[str, Any]:
        await self._ensure_connected()
        uid = str(user_id)
        summary = f"Reflection: {report_data.get('findings', ['completed'])[0] if report_data.get('findings') else 'completed'}"
        from uuid import uuid4
        rid = str(uuid4())
        disk_path = await self.disk.archive_reflection(uid, rid, report_data)
        stored_id = await self.mongo.insert_reflection({
            "_id": rid,
            "user_id": uid,
            "job_id": str(job_id) if job_id else None,
            "company": company,
            "task_type": report_data.get("task_type"),
            "summary": summary[:500],
            "findings": report_data.get("findings", [])[:5],
            "improvements": report_data.get("improvements", [])[:5],
            "score_before": report_data.get("score_before"),
            "score_after": report_data.get("score_after"),
            "disk_path": disk_path,
            "compressed": False,
            "content_in_ram": False,
        })
        await self.compressor.maybe_compress(uid)
        return {"report_id": rid, "disk_path": disk_path, "summary": summary}

    def evict_context(self) -> None:
        self.context.evict_all()


def _content_to_text(content: dict[str, Any]) -> str:
    parts = []
    for key, value in content.items():
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            parts.append(" ".join(str(v) for v in value))
        elif isinstance(value, dict):
            parts.append(str(value))
    return " ".join(parts)[:2000]
