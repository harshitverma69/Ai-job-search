"""Qdrant vector collection definitions and setup."""

from qdrant_client.models import Distance, VectorParams

from infrastructure.db.connection.qdrant import get_qdrant_client
from infrastructure.db.settings import get_db_settings

JOBS_VECTORS = "jobs_vectors"
RESUMES_VECTORS = "resumes_vectors"
COVER_LETTERS_VECTORS = "cover_letters_vectors"
MEMORY_VECTORS = "memory_vectors"
FEEDBACK_VECTORS = "feedback_vectors"

ALL_VECTOR_COLLECTIONS: tuple[str, ...] = (
    JOBS_VECTORS,
    RESUMES_VECTORS,
    COVER_LETTERS_VECTORS,
    MEMORY_VECTORS,
    FEEDBACK_VECTORS,
)


def setup_qdrant_collections(vector_size: int | None = None) -> list[str]:
    """Create all Qdrant collections if they do not exist. Returns created collection names."""
    settings = get_db_settings()
    size = vector_size or settings.qdrant_vector_size
    client = get_qdrant_client()

    existing = {collection.name for collection in client.get_collections().collections}
    created: list[str] = []

    for collection_name in ALL_VECTOR_COLLECTIONS:
        if collection_name in existing:
            continue
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=size, distance=Distance.COSINE),
        )
        created.append(collection_name)

    return created
