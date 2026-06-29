import pytest

from core.events import EventPublisher, EventType, get_event_bus, reset_event_bus


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_publisher_emits_event():
    publisher = EventPublisher()
    published = await publisher.publish(
        EventType.JOB_FOUND,
        source="test",
        payload={"job_ids": ["j-1"]},
        aggregate_id="user-1",
        aggregate_type="job_search",
        trace_id="trace-1",
    )
    assert published is True
    log = get_event_bus().get_event_log()
    assert log[-1].event_type == EventType.JOB_FOUND
    assert log[-1].metadata["source"] == "test"


@pytest.mark.asyncio
async def test_publisher_rejects_invalid_payload():
    publisher = EventPublisher()
    with pytest.raises(ValueError):
        await publisher.publish(
            EventType.JOB_FOUND,
            source="test",
            payload="not-a-dict",  # type: ignore[arg-type]
            aggregate_id="user-1",
            aggregate_type="job_search",
        )
