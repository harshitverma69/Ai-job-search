"""Base service — event emission and shared scaffolding hooks."""

from typing import Any

from core.events import DomainEvent, EventType, get_event_bus


class BaseService:
    """All domain services extend this — business logic only, no HTTP."""

    def __init__(self, event_bus=None) -> None:
        self._event_bus = event_bus or get_event_bus()

    async def emit(
        self,
        event_type: EventType,
        aggregate_id: str,
        aggregate_type: str,
        payload: dict[str, Any] | None = None,
        correlation_id: str | None = None,
    ) -> None:
        await self._event_bus.publish(
            DomainEvent(
                event_type=event_type,
                aggregate_id=aggregate_id,
                aggregate_type=aggregate_type,
                payload=payload or {},
                correlation_id=correlation_id,
            )
        )
