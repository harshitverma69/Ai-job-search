import pytest

from core.memory.mongo_store import MongoMemoryStore
from core.memory.store import InMemoryMemoryStore, set_memory_store


@pytest.fixture(autouse=True)
def reset_store():
    set_memory_store(InMemoryMemoryStore())
    yield
    set_memory_store(InMemoryMemoryStore())


@pytest.mark.asyncio
async def test_mongo_memory_store_save_and_recall():
    try:
        import mongomock_motor
    except ImportError:
        pytest.skip("mongomock_motor not installed")

    from unittest.mock import patch

    mock_client = mongomock_motor.AsyncMongoMockClient()
    db = mock_client["test_memory"]

    async def _get_collection(self):
        if self._collection is None:
            self._client = mock_client
            self._collection = db["memory_entries"]
        return self._collection

    store = MongoMemoryStore()
    with patch.object(MongoMemoryStore, "_get_collection", _get_collection):
        memory_id = await store.save(
            user_id="u1",
            agent="resume",
            content={"user_profile": {"skills": ["Python"]}},
        )
        assert memory_id

        entries = await store.recall_top_k(user_id="u1", query="python", agent="resume", k=5)
        assert len(entries) == 1
        assert entries[0]["content"]["user_profile"]["skills"] == ["Python"]
