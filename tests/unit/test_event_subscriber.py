import pytest

from core.events import EventSubscriber, EventType, get_event_bus, reset_event_bus
from core.events.types import DomainEvent


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_subscriber_on_and_unsubscribe_all():
    subscriber = EventSubscriber()
    received = []

    async def handler(event: DomainEvent):
        received.append(event)

    subscriber.on(EventType.MEMORY_UPDATED, handler)
    await get_event_bus().publish(
        DomainEvent(
            event_type=EventType.MEMORY_UPDATED,
            aggregate_id="m-1",
            aggregate_type="memory",
        )
    )
    assert len(received) == 1
    subscriber.unsubscribe_all()
    await get_event_bus().publish(
        DomainEvent(
            event_type=EventType.MEMORY_UPDATED,
            aggregate_id="m-2",
            aggregate_type="memory",
        ),
        skip_idempotency=True,
    )
    assert len(received) == 1
