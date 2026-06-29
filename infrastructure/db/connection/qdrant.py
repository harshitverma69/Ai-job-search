"""Qdrant client connection."""

from qdrant_client import QdrantClient

from infrastructure.db.settings import get_db_settings

_client: QdrantClient | None = None


def connect_qdrant() -> QdrantClient:
    global _client
    if _client is not None:
        return _client

    settings = get_db_settings()
    _client = QdrantClient(url=settings.qdrant_url)
    return _client


def disconnect_qdrant() -> None:
    global _client
    _client = None


def get_qdrant_client() -> QdrantClient:
    if _client is None:
        return connect_qdrant()
    return _client
