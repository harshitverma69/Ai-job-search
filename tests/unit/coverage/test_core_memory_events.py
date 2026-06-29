"""100% coverage for core memory, events, and semantic store modules."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.config import get_settings
from core.events import DomainEvent, EventBus, EventType, get_event_bus, reset_event_bus
from core.events.bus import HybridEventBus
from core.events.redis_bridge import CHANNEL, RedisEventBridge
from core.memory.integration import MemoryIntegration
from core.memory.mongo_store import MongoMemoryStore
from core.memory.semantic_store import SemanticMemoryStore, _expand_embedding
from core.memory.store import InMemoryMemoryStore, get_memory_store, set_memory_store


@pytest.fixture(autouse=True)
def clean_globals():
    import core.events.bus as bus_module

    bus_module._bus = None
    reset_event_bus()
    set_memory_store(InMemoryMemoryStore())
    import core.memory.store as store_module

    store_module._store = None
    get_settings.cache_clear()
    yield
    bus_module._bus = None
    reset_event_bus()
    set_memory_store(InMemoryMemoryStore())
    store_module._store = None
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# redis_bridge
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_redis_bridge_publish_and_recent_events():
    mock_client = AsyncMock()
    mock_client.publish = AsyncMock()
    mock_client.lpush = AsyncMock()
    mock_client.ltrim = AsyncMock()
    payload_json = json.dumps({"event_id": "e1", "event_type": "job.found"})
    mock_client.lrange = AsyncMock(return_value=[payload_json])

    bridge = RedisEventBridge(redis_url="redis://localhost:6379/0")
    with patch("redis.asyncio.from_url", return_value=mock_client) as from_url:
        event = DomainEvent(
            event_type=EventType.JOB_FOUND,
            aggregate_id="j-1",
            aggregate_type="job",
            payload={"title": "Engineer"},
            correlation_id="corr-1",
        )
        await bridge.publish(event)
        await bridge.recent_events(limit=10)
        await bridge.close()

        from_url.assert_called_once()
        mock_client.publish.assert_awaited_once()
        mock_client.lpush.assert_awaited_once_with(f"{CHANNEL}:log", mock_client.publish.call_args[0][1])
        mock_client.ltrim.assert_awaited_once()
        mock_client.aclose.assert_awaited_once()


@pytest.mark.asyncio
async def test_redis_bridge_publish_failure_returns_gracefully():
    mock_client = AsyncMock()
    mock_client.publish = AsyncMock(side_effect=ConnectionError("redis down"))

    bridge = RedisEventBridge(redis_url="redis://localhost:6379/0")
    with patch("redis.asyncio.from_url", return_value=mock_client):
        event = DomainEvent(
            event_type=EventType.JOB_FOUND,
            aggregate_id="j-1",
            aggregate_type="job",
        )
        await bridge.publish(event)
        assert await bridge.recent_events() == []


@pytest.mark.asyncio
async def test_redis_bridge_recent_events_parse_failure():
    mock_client = AsyncMock()
    mock_client.lrange = AsyncMock(side_effect=RuntimeError("read failed"))

    bridge = RedisEventBridge()
    bridge._client = mock_client
    assert await bridge.recent_events() == []


@pytest.mark.asyncio
async def test_redis_bridge_close_no_client():
    bridge = RedisEventBridge()
    await bridge.close()


@pytest.mark.asyncio
async def test_redis_bridge_reuses_client():
    mock_client = AsyncMock()
    bridge = RedisEventBridge()
    with patch("redis.asyncio.from_url", return_value=mock_client):
        bridge._get_client()
        bridge._get_client()
        assert bridge._client is mock_client


# ---------------------------------------------------------------------------
# mongo_store
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mongo_store_archive_compress_close_and_get_collection():
    try:
        import mongomock_motor
    except ImportError:
        pytest.skip("mongomock_motor not installed")

    mock_client = mongomock_motor.AsyncMongoMockClient()
    db = mock_client["test_memory"]
    collection = db["memory_entries"]

    store = MongoMemoryStore()

    async def _get_collection(self):
        if self._collection is None:
            self._client = mock_client
            self._collection = collection
            await mock_client.admin.command("ping")
        return self._collection

    with patch.object(MongoMemoryStore, "_get_collection", _get_collection):
        for i in range(12):
            await store.save(
                user_id="u-compress",
                agent="resume",
                content={"idx": i},
            )

        entries = await store.recall_top_k(user_id="u-compress", query="", agent="resume", k=20)
        assert len(entries) == 12

        compressed = await store.compress_old_entries("u-compress")
        assert compressed == 2

        remaining_after_compress = await store.recall_top_k(
            user_id="u-compress", query="", agent="resume", k=20
        )
        assert len(remaining_after_compress) == 10

        oldest_id = remaining_after_compress[-1]["id"]
        archived_path = await store.archive(oldest_id)
        assert archived_path == f"archived://{oldest_id}"

        remaining = await store.recall_top_k(user_id="u-compress", query="", agent="resume", k=20)
        assert len(remaining) == 9

        store.close()
        assert store._client is None
        assert store._collection is None


@pytest.mark.asyncio
async def test_mongo_store_compress_below_threshold():
    try:
        import mongomock_motor
    except ImportError:
        pytest.skip("mongomock_motor not installed")

    mock_client = mongomock_motor.AsyncMongoMockClient()
    collection = mock_client["test_memory"]["memory_entries"]
    store = MongoMemoryStore()

    async def _get_collection(self):
        if self._collection is None:
            self._client = mock_client
            self._collection = collection
        return self._collection

    with patch.object(MongoMemoryStore, "_get_collection", _get_collection):
        await store.save(user_id="u-small", agent="memory", content={"x": 1})
        assert await store.compress_old_entries("u-small") == 0


@pytest.mark.asyncio
async def test_mongo_store_get_collection_motor_mock():
    try:
        import mongomock_motor
    except ImportError:
        pytest.skip("mongomock_motor not installed")

    mock_client = mongomock_motor.AsyncMongoMockClient()

    with patch("motor.motor_asyncio.AsyncIOMotorClient", return_value=mock_client):
        get_settings.cache_clear()
        with patch.object(get_settings(), "mongodb_uri", "mongodb://localhost:27017"):
            store = MongoMemoryStore()
            col = await store._get_collection()
            assert col is not None
            col2 = await store._get_collection()
            assert col2 is col


# ---------------------------------------------------------------------------
# store.py
# ---------------------------------------------------------------------------


def test_get_memory_store_in_memory_when_no_uri(monkeypatch):
    monkeypatch.delenv("MONGODB_URI", raising=False)
    get_settings.cache_clear()
    import core.memory.store as store_module

    store_module._store = None
    store = get_memory_store()
    assert isinstance(store, InMemoryMemoryStore)


def test_get_memory_store_mongodb_success(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    get_settings.cache_clear()
    import core.memory.store as store_module

    store_module._store = None
    with patch("core.memory.mongo_store.MongoMemoryStore") as mock_cls:
        mock_cls.return_value = MagicMock(name="MongoMemoryStore")
        store = get_memory_store()
        mock_cls.assert_called_once()
        assert store is mock_cls.return_value


def test_get_memory_store_mongodb_init_fallback(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    get_settings.cache_clear()
    import core.memory.store as store_module

    store_module._store = None
    with patch("core.memory.mongo_store.MongoMemoryStore", side_effect=ImportError("no motor")):
        store = get_memory_store()
        assert isinstance(store, InMemoryMemoryStore)


@pytest.mark.asyncio
async def test_in_memory_archive_and_compress():
    store = InMemoryMemoryStore()
    memory_id = await store.save(user_id="u1", agent="job_search", content={"a": 1})
    path = await store.archive(memory_id)
    assert path == f"archived://{memory_id}"

    for i in range(11):
        await store.save(user_id="u1", agent="job_search", content={"i": i})
    compressed = await store.compress_old_entries("u1")
    assert compressed == 2
    remaining = await store.recall_top_k(user_id="u1", query="", agent="job_search", k=20)
    assert len(remaining) == 10


# ---------------------------------------------------------------------------
# semantic_store
# ---------------------------------------------------------------------------


def test_expand_embedding_variants():
    assert _expand_embedding([], 4) == [0.0, 0.0, 0.0, 0.0]
    assert _expand_embedding([1.0, 2.0], 5) == [1.0, 2.0, 1.0, 2.0, 1.0]
    assert _expand_embedding([1.0, 2.0, 3.0, 4.0, 5.0], 3) == [1.0, 2.0, 3.0]


@pytest.mark.asyncio
async def test_semantic_store_qdrant_save_and_search():
    store = SemanticMemoryStore()
    mock_repo = MagicMock()
    mock_repo.upsert = MagicMock()
    mock_repo.search = MagicMock(
        return_value=[
            {
                "user_id": "u1",
                "agent": "resume",
                "memory_id": "m1",
                "text": "python engineer",
                "content": {"skill": "python"},
                "score": 0.95,
            }
        ]
    )

    with (
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("infrastructure.db.repositories.vector_repository.VectorRepository", return_value=mock_repo),
    ):
        mid = await store.save(
            memory_id="m1",
            user_id="u1",
            agent="resume",
            text="python engineer",
            content={"skill": "python"},
        )
        assert mid == "m1"
        mock_repo.upsert.assert_called_once()

        hits = await store.search(user_id="u1", query="python", agent="resume", k=3)
        assert len(hits) == 1
        assert hits[0]["id"] == "m1"


@pytest.mark.asyncio
async def test_semantic_store_qdrant_search_filters_agent_and_user():
    store = SemanticMemoryStore()
    mock_repo = MagicMock()
    mock_repo.search = MagicMock(
        return_value=[
            {"user_id": "other", "agent": "resume", "memory_id": "x1", "text": "x"},
            {"user_id": "u1", "agent": "other", "memory_id": "x2", "text": "x"},
            {"user_id": "u1", "agent": "resume", "memory_id": "m2", "text": "match", "content": {}, "score": 0.8},
        ]
    )

    with (
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("infrastructure.db.repositories.vector_repository.VectorRepository", return_value=mock_repo),
    ):
        hits = await store.search(user_id="u1", query="match", agent="resume", k=5)
        assert len(hits) == 1
        assert hits[0]["id"] == "m2"


@pytest.mark.asyncio
async def test_semantic_store_fallback_save_and_search():
    store = SemanticMemoryStore()
    with patch(
        "infrastructure.db.repositories.vector_repository.VectorRepository",
        side_effect=RuntimeError("qdrant unavailable"),
    ):
        mid = await store.save(
            memory_id="fb1",
            user_id="u-fb",
            agent="memory",
            text="fallback text",
            content={"k": "v"},
        )
        assert mid == "fb1"
        hits = await store.search(user_id="u-fb", query="fallback", agent="memory", k=3)
        assert len(hits) >= 1
        assert hits[0]["id"] == "fb1"


# ---------------------------------------------------------------------------
# integration.py semantic paths
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_memory_integration_semantic_query_and_persist():
    store = InMemoryMemoryStore()
    integration = MemoryIntegration(store=store)

    mock_semantic = AsyncMock()
    mock_semantic.search = AsyncMock(
        return_value=[{"id": "sem-1", "agent": "job_search", "summary": "semantic hit", "content": {}}]
    )
    mock_semantic.save = AsyncMock(return_value="sem-1")

    with patch("core.memory.semantic_store.SemanticMemoryStore", return_value=mock_semantic):
        memories = await integration.query_before_execution(
            user_id="u1",
            agent="job_search",
            query="engineer",
            k=5,
        )
        assert any(m.get("id") == "sem-1" for m in memories)

        memory_id = await integration.persist_after_execution(
            user_id="u1",
            agent="job_search",
            output={"summary": "found jobs", "count": 3},
            correlation_id="corr-1",
            trace_id="trace-1",
        )
        assert memory_id
        mock_semantic.save.assert_awaited_once()


@pytest.mark.asyncio
async def test_memory_integration_semantic_exception_swallowed():
    store = InMemoryMemoryStore()
    integration = MemoryIntegration(store=store)

    with patch("core.memory.semantic_store.SemanticMemoryStore", side_effect=RuntimeError("boom")):
        memories = await integration.query_before_execution(
            user_id="u1",
            agent="job_search",
            query="x",
        )
        assert memories == []

        mid = await integration.persist_after_execution(
            user_id="u1",
            agent="job_search",
            output={"data": 1},
        )
        assert mid


# ---------------------------------------------------------------------------
# bus.py
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_event_bus_sync_handler_and_unsubscribe():
    bus = EventBus()
    seen: list[str] = []

    def sync_handler(_event: DomainEvent) -> None:
        seen.append("sync")

    bus.subscribe(EventType.JOB_STORED, sync_handler)
    await bus.publish(
        DomainEvent(event_type=EventType.JOB_STORED, aggregate_id="a", aggregate_type="job")
    )
    assert seen == ["sync"]

    bus.unsubscribe(EventType.JOB_STORED, sync_handler)
    await bus.publish(
        DomainEvent(event_type=EventType.JOB_STORED, aggregate_id="b", aggregate_type="job")
    )
    assert seen == ["sync"]


@pytest.mark.asyncio
async def test_event_bus_handler_timeout_goes_to_dlq():
    bus = EventBus(max_retries=1, handler_timeout_seconds=0.01, retry_delay_seconds=0.01)

    async def slow_handler(_event: DomainEvent) -> None:
        await asyncio.sleep(1)

    bus.subscribe(EventType.RESUME_GENERATED, slow_handler)
    await bus.publish(
        DomainEvent(
            event_type=EventType.RESUME_GENERATED,
            aggregate_id="r-1",
            aggregate_type="resume",
        )
    )
    assert bus.dlq_count() == 1
    assert bus.get_dlq()[0].handler_name == "slow_handler"


@pytest.mark.asyncio
async def test_event_bus_idempotency_cache_eviction():
    bus = EventBus(idempotency_cache_size=2)
    for i in range(3):
        await bus.publish(
            DomainEvent(
                event_type=EventType.JOB_FOUND,
                aggregate_id=f"j-{i}",
                aggregate_type="job",
            )
        )
    assert len(bus._processed_keys) == 2


@pytest.mark.asyncio
async def test_event_bus_skip_idempotency_and_override():
    bus = EventBus()
    event = DomainEvent(
        event_type=EventType.MEMORY_UPDATED,
        aggregate_id="m-1",
        aggregate_type="memory",
    )
    assert await bus.publish(event, skip_idempotency=True) is True
    assert await bus.publish(event, skip_idempotency=True) is True


@pytest.mark.asyncio
async def test_event_bus_mark_processed_duplicate_key():
    bus = EventBus()
    bus._mark_processed("key-a")
    bus._mark_processed("key-a")
    assert "key-a" in bus._processed_keys


@pytest.mark.asyncio
async def test_hybrid_event_bus_publishes_to_redis():
    bridge = AsyncMock(spec=RedisEventBridge)
    bridge.publish = AsyncMock()
    bus = HybridEventBus(redis_bridge=bridge)
    event = DomainEvent(
        event_type=EventType.APPLICATION_SUBMITTED,
        aggregate_id="app-1",
        aggregate_type="application",
    )
    assert await bus.publish(event) is True
    bridge.publish.assert_awaited_once_with(event)


@pytest.mark.asyncio
async def test_hybrid_event_bus_skips_redis_on_idempotent_duplicate():
    bridge = AsyncMock(spec=RedisEventBridge)
    bridge.publish = AsyncMock()
    bus = HybridEventBus(redis_bridge=bridge)
    event = DomainEvent(
        event_type=EventType.JOB_RANKED,
        aggregate_id="j-1",
        aggregate_type="job",
    )
    assert await bus.publish(event) is True
    assert await bus.publish(event) is False
    bridge.publish.assert_awaited_once()


def test_get_event_bus_redis_fallback(monkeypatch):
    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "true")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    get_settings.cache_clear()
    import core.events.bus as bus_module

    bus_module._bus = None
    with patch("core.events.redis_bridge.RedisEventBridge", side_effect=ImportError("no redis")):
        bus = get_event_bus()
        assert isinstance(bus, EventBus)


def test_get_event_bus_redis_hybrid(monkeypatch):
    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "true")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    get_settings.cache_clear()
    import core.events.bus as bus_module

    bus_module._bus = None
    bridge = RedisEventBridge()
    bridge.publish = AsyncMock()
    with patch("core.events.redis_bridge.RedisEventBridge", return_value=bridge):
        bus = get_event_bus()
        assert isinstance(bus, HybridEventBus)
    bus_module._bus = None


@pytest.mark.asyncio
async def test_event_bus_retry_delay_between_attempts():
    bus = EventBus(max_retries=3, retry_delay_seconds=0.01)
    attempts = {"n": 0}

    async def flaky_handler(_event: DomainEvent) -> None:
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise RuntimeError("transient")

    bus.subscribe(EventType.JOB_ENRICHED, flaky_handler)
    await bus.publish(
        DomainEvent(
            event_type=EventType.JOB_ENRICHED,
            aggregate_id="j-retry",
            aggregate_type="job",
        )
    )
    assert attempts["n"] == 2
    assert bus.dlq_count() == 0


@pytest.mark.asyncio
async def test_in_memory_compress_at_threshold_returns_zero():
    store = InMemoryMemoryStore()
    for i in range(10):
        await store.save(user_id="u-thresh", agent="memory", content={"i": i})
    assert await store.compress_old_entries("u-thresh") == 0


@pytest.mark.asyncio
async def test_semantic_store_qdrant_search_break_at_k():
    store = SemanticMemoryStore()
    mock_repo = MagicMock()
    mock_repo.search = MagicMock(
        return_value=[
            {"user_id": "u1", "agent": "resume", "memory_id": f"m{i}", "text": f"t{i}", "content": {}, "score": 0.9 - i * 0.1}
            for i in range(5)
        ]
    )
    with (
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("infrastructure.db.repositories.vector_repository.VectorRepository", return_value=mock_repo),
    ):
        hits = await store.search(user_id="u1", query="t", agent="resume", k=2)
        assert len(hits) == 2


@pytest.mark.asyncio
async def test_semantic_store_fallback_filters_agent():
    store = SemanticMemoryStore()
    with patch(
        "infrastructure.db.repositories.vector_repository.VectorRepository",
        side_effect=RuntimeError("down"),
    ):
        await store.save(memory_id="a1", user_id="u1", agent="resume", text="one", content={})
        await store.save(memory_id="a2", user_id="u1", agent="other", text="two", content={})
        hits = await store.search(user_id="u1", query="one", agent="resume", k=5)
        assert all(h["agent"] == "resume" for h in hits)


@pytest.mark.asyncio
async def test_memory_integration_store_reflection_and_persist_model_output():
    from core.base_agent import AgentContext
    from core.schemas import JobSearchMetadata, JobSearchOutput, JobRecord

    store = InMemoryMemoryStore()
    integration = MemoryIntegration(store=store)
    ctx = AgentContext(user_id="u-reflect")
    output = JobSearchOutput(
        jobs=[JobRecord(title="Dev", company="Acme", source="mock")],
        metadata=JobSearchMetadata(total_found=1),
    )
    reflection_id = await integration.store_reflection(
        context=ctx,
        agent="job_search",
        reflection={"insight": "ok"},
    )
    model_id = await integration.persist_model_output(
        context=ctx,
        agent="job_search",
        output=output,
    )
    assert reflection_id
    assert model_id


def test_mongo_store_close_without_client():
    store = MongoMemoryStore()
    store.close()
    assert store._client is None


def test_event_bus_reset_and_clear():
    bus = get_event_bus()
    bus.subscribe(EventType.FAILURE, lambda e: None)
    bus.reset()
    assert bus.dlq_count() == 0
    assert bus.get_event_log() == []
