import pytest

from core.events import DomainEvent, EventType, reset_event_bus
from core.events.bus import HybridEventBus
from core.events.redis_bridge import RedisEventBridge


class FakeRedisBridge(RedisEventBridge):
    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    async def publish(self, event: DomainEvent) -> None:
        self.published.append(event)


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_hybrid_bus_fans_out_to_redis():
    bridge = FakeRedisBridge()
    bus = HybridEventBus(redis_bridge=bridge)
    event = DomainEvent(
        event_type=EventType.JOB_FOUND,
        aggregate_id="job-1",
        aggregate_type="job",
        payload={"count": 3},
    )
    await bus.publish(event)
    assert len(bus.get_event_log()) == 1
    assert len(bridge.published) == 1
    assert bridge.published[0].event_type == EventType.JOB_FOUND
