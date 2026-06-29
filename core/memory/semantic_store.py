"""Semantic memory via Qdrant with in-process fallback."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from agents.ats_agent.engine.embeddings import cosine_similarity, text_embedding
from core.config import get_settings
from core.logger import get_logger

logger = get_logger(__name__)

MEMORY_COLLECTION = "memory_vectors"


def _expand_embedding(vector: list[float], target_size: int) -> list[float]:
    if not vector:
        return [0.0] * target_size
    if len(vector) >= target_size:
        return vector[:target_size]
    expanded: list[float] = []
    while len(expanded) < target_size:
        expanded.extend(vector)
    return expanded[:target_size]


class SemanticMemoryStore:
    """
    Vector-backed semantic recall for agent memory.
    Falls back to in-process cosine search when Qdrant is unavailable.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._fallback: dict[str, list[dict[str, Any]]] = {}
        self._vector_size = 1536

    async def save(
        self,
        *,
        memory_id: str,
        user_id: str,
        agent: str,
        text: str,
        content: dict[str, Any],
    ) -> str:
        vector = _expand_embedding(text_embedding(text), self._vector_size)
        payload = {
            "memory_id": memory_id,
            "user_id": user_id,
            "agent": agent,
            "text": text[:500],
            "content": content,
        }

        try:
            from infrastructure.db.qdrant_collections import MEMORY_VECTORS, setup_qdrant_collections
            from infrastructure.db.repositories.vector_repository import VectorRepository

            setup_qdrant_collections(vector_size=self._vector_size)
            VectorRepository().upsert(MEMORY_VECTORS, memory_id, vector, payload)
            return memory_id
        except Exception as exc:
            logger.warning("semantic_memory_qdrant_fallback", error=str(exc))
            self._fallback.setdefault(user_id, []).append({
                "id": memory_id,
                "agent": agent,
                "vector": vector,
                "content": content,
                "summary": text[:500],
            })
            return memory_id

    async def search(
        self,
        *,
        user_id: str,
        query: str,
        agent: str | None = None,
        k: int = 5,
    ) -> list[dict[str, Any]]:
        query_vector = _expand_embedding(text_embedding(query), self._vector_size)

        try:
            from infrastructure.db.qdrant_collections import MEMORY_VECTORS, setup_qdrant_collections
            from infrastructure.db.repositories.vector_repository import VectorRepository

            setup_qdrant_collections(vector_size=self._vector_size)
            hits = VectorRepository().search(MEMORY_VECTORS, query_vector, limit=k * 3)
            results: list[dict[str, Any]] = []
            for hit in hits:
                if hit.get("user_id") != user_id:
                    continue
                if agent and hit.get("agent") != agent:
                    continue
                results.append({
                    "id": hit.get("memory_id", hit.get("external_id")),
                    "agent": hit.get("agent"),
                    "summary": hit.get("text", ""),
                    "content": hit.get("content", {}),
                    "score": hit.get("score", 0.0),
                })
                if len(results) >= k:
                    break
            return results
        except Exception as exc:
            logger.warning("semantic_memory_search_fallback", error=str(exc))
            return self._fallback_search(user_id, query_vector, agent, k)

    def _fallback_search(
        self,
        user_id: str,
        query_vector: list[float],
        agent: str | None,
        k: int,
    ) -> list[dict[str, Any]]:
        entries = self._fallback.get(user_id, [])
        scored: list[tuple[float, dict]] = []
        for entry in entries:
            if agent and entry.get("agent") != agent:
                continue
            score = cosine_similarity(query_vector[:32], entry["vector"][:32])
            scored.append((score, entry))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "id": entry["id"],
                "agent": entry["agent"],
                "summary": entry.get("summary", ""),
                "content": entry.get("content", {}),
                "score": score,
            }
            for score, entry in scored[:k]
        ]
