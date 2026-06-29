import pytest

from core.events import DomainEvent, EventBus, EventType, get_event_bus, reset_event_bus


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_publish_and_log():
    bus = get_event_bus()
    event = DomainEvent(
        event_type=EventType.JOB_MATCHED,
        aggregate_id="job-1",
        aggregate_type="job",
        payload={"score": 92.5},
    )
    await bus.publish(event)
    log = bus.get_event_log()
    assert len(log) == 1
    assert log[0].event_type == EventType.JOB_MATCHED


@pytest.mark.asyncio
async def test_subscribe_handler():
    bus = get_event_bus()
    received = []

    async def handler(event: DomainEvent):
        received.append(event)

    bus.subscribe(EventType.RESUME_GENERATED, handler)
    await bus.publish(
        DomainEvent(
            event_type=EventType.RESUME_GENERATED,
            aggregate_id="r-1",
            aggregate_type="resume",
        )
    )
    assert len(received) == 1


@pytest.mark.asyncio
async def test_idempotency_skips_duplicate():
    bus = get_event_bus()
    calls = []

    async def handler(_event: DomainEvent):
        calls.append(1)

    bus.subscribe(EventType.JOB_FOUND, handler)
    event = DomainEvent(
        event_type=EventType.JOB_FOUND,
        aggregate_id="j-1",
        aggregate_type="job",
        payload={},
    )
    assert await bus.publish(event) is True
    assert await bus.publish(event) is False
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_retry_then_dlq():
    bus = EventBus(max_retries=2, retry_delay_seconds=0.01)
    attempts = {"count": 0}

    async def failing_handler(_event: DomainEvent):
        attempts["count"] += 1
        raise RuntimeError("handler failed")

    bus.subscribe(EventType.JOB_RANKED, failing_handler)
    await bus.publish(
        DomainEvent(
            event_type=EventType.JOB_RANKED,
            aggregate_id="j-1",
            aggregate_type="job",
        )
    )
    assert attempts["count"] == 2
    assert bus.dlq_count() == 1


@pytest.mark.asyncio
async def test_parallel_handlers():
    bus = get_event_bus()
    order = []

    async def handler_a(_event: DomainEvent):
        order.append("a")

    async def handler_b(_event: DomainEvent):
        order.append("b")

    bus.subscribe(EventType.ATS_SCORED, handler_a)
    bus.subscribe(EventType.ATS_SCORED, handler_b)
    await bus.publish(
        DomainEvent(
            event_type=EventType.ATS_SCORED,
            aggregate_id="r-1",
            aggregate_type="resume",
        )
    )
    assert set(order) == {"a", "b"}
