from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

import hashlib

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class VectorStore:
    """Qdrant vector store for semantic job search and agent memory."""

    def __init__(self, collection: str | None = None) -> None:
        settings = get_settings()
        self.client = QdrantClient(url=settings.qdrant_url)
        self.collection = collection or settings.qdrant_collection
        self._ensure_collection()

    def _ensure_collection(self, vector_size: int = 1536) -> None:
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if self.collection not in collections:
                self.client.create_collection(
                    collection_name=self.collection,
                    vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
                )
                logger.info("qdrant_collection_created", collection=self.collection)
        except Exception as exc:
            logger.warning("qdrant_unavailable", error=str(exc))

    def upsert_job(self, job_id: str, embedding: list[float], payload: dict) -> None:
        try:
            point_id = int(hashlib.md5(job_id.encode()).hexdigest()[:15], 16)
            self.client.upsert(
                collection_name=self.collection,
                points=[PointStruct(id=point_id, vector=embedding, payload={**payload, "original_id": job_id})],
            )
        except Exception as exc:
            logger.warning("qdrant_upsert_failed", error=str(exc))

    def search_similar(self, embedding: list[float], limit: int = 10) -> list[dict]:
        try:
            results = self.client.search(
                collection_name=self.collection,
                query_vector=embedding,
                limit=limit,
            )
            return [{"id": r.id, "score": r.score, **r.payload} for r in results]
        except Exception as exc:
            logger.warning("qdrant_search_failed", error=str(exc))
            return []
