"""Tests for Redis event consumer."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.events import DomainEvent, EventType, reset_event_bus
from core.events.bus import EventBus
from core.events.redis_consumer import RedisEventConsumer


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


def test_deserialize_domain_event():
    payload = json.dumps(
        {
            "event_id": "evt-1",
            "event_type": EventType.JOB_FOUND.value,
            "aggregate_id": "job-1",
            "aggregate_type": "job",
            "payload": {"title": "Engineer"},
            "metadata": {"trace_id": "t-1"},
            "correlation_id": "corr-1",
        }
    )
    event = RedisEventConsumer.deserialize(payload)
    assert event.event_id == "evt-1"
    assert event.event_type == EventType.JOB_FOUND
    assert event.payload["title"] == "Engineer"


@pytest.mark.asyncio
async def test_consumer_dispatches_to_bus():
    bus = EventBus()
    seen: list[str] = []

    async def handler(event: DomainEvent) -> None:
        seen.append(event.aggregate_id)

    bus.subscribe(EventType.JOB_FOUND, handler)
    consumer = RedisEventConsumer(bus=bus)

    payload = json.dumps(
        {
            "event_id": "evt-2",
            "event_type": EventType.JOB_FOUND.value,
            "aggregate_id": "job-2",
            "aggregate_type": "job",
            "payload": {},
            "metadata": {},
        }
    )
    await consumer._handle_message(payload)
    assert seen == ["job-2"]


@pytest.mark.asyncio
async def test_consumer_idempotent_duplicate_skips_handlers():
    bus = EventBus()
    seen: list[str] = []

    async def handler(event: DomainEvent) -> None:
        seen.append(event.aggregate_id)

    bus.subscribe(EventType.JOB_RANKED, handler)
    consumer = RedisEventConsumer(bus=bus)

    payload = json.dumps(
        {
            "event_id": "evt-dup",
            "event_type": EventType.JOB_RANKED.value,
            "aggregate_id": "job-dup",
            "aggregate_type": "job",
            "payload": {},
            "metadata": {},
        }
    )
    await consumer._handle_message(payload)
    await consumer._handle_message(payload)
    assert seen == ["job-dup"]


@pytest.mark.asyncio
async def test_consumer_listen_subscribes_and_exits():
    bus = EventBus()
    consumer = RedisEventConsumer(bus=bus)

    async def get_message(**kwargs):
        consumer._running = False
        return None

    mock_pubsub = AsyncMock()
    mock_pubsub.get_message = get_message
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.aclose = AsyncMock()

    mock_client = AsyncMock()
    mock_client.pubsub = MagicMock(return_value=mock_pubsub)
    mock_client.aclose = AsyncMock()

    with patch("redis.asyncio.from_url", return_value=mock_client):
        consumer._running = True
        await consumer._listen()

    mock_pubsub.subscribe.assert_awaited_once()
