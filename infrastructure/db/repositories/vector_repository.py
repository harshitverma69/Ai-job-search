"""Qdrant vector repository — embeddings only, no structured data."""

import hashlib
from typing import Any

from qdrant_client.models import PointStruct

from infrastructure.db.connection.qdrant import get_qdrant_client
from infrastructure.db.qdrant_collections import ALL_VECTOR_COLLECTIONS


class VectorRepository:
    def _point_id(self, external_id: str) -> int:
        return int(hashlib.md5(external_id.encode(), usedforsecurity=False).hexdigest()[:15], 16)

    def upsert(
        self,
        collection: str,
        point_id: str,
        vector: list[float],
        payload: dict[str, Any],
    ) -> None:
        if collection not in ALL_VECTOR_COLLECTIONS:
            raise ValueError(f"Unknown vector collection: {collection}")

        client = get_qdrant_client()
        client.upsert(
            collection_name=collection,
            points=[
                PointStruct(
                    id=self._point_id(point_id),
                    vector=vector,
                    payload={**payload, "external_id": point_id},
                )
            ],
        )

    def search(self, collection: str, vector: list[float], limit: int = 10) -> list[dict[str, Any]]:
        if collection not in ALL_VECTOR_COLLECTIONS:
            raise ValueError(f"Unknown vector collection: {collection}")

        client = get_qdrant_client()
        results = client.search(collection_name=collection, query_vector=vector, limit=limit)
        return [{"id": r.id, "score": r.score, **r.payload} for r in results]

    def delete(self, collection: str, point_id: str) -> None:
        if collection not in ALL_VECTOR_COLLECTIONS:
            raise ValueError(f"Unknown vector collection: {collection}")

        client = get_qdrant_client()
        client.delete(collection_name=collection, points_selector=[self._point_id(point_id)])
