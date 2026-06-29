from fastapi import APIRouter

from core.events import get_event_bus

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/")
async def list_events(limit: int = 50):
    bus = get_event_bus()
    events = bus.get_event_log(limit=limit)
    redis_events: list[dict] = []
    if hasattr(bus, "_redis_bridge") and bus._redis_bridge is not None:
        redis_events = await bus._redis_bridge.recent_events(limit=limit)
    return {
        "count": len(events),
        "events": [e.model_dump() for e in events],
        "redis_trace_count": len(redis_events),
        "redis_events": redis_events,
    }
