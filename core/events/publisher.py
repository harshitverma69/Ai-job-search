"""Event publisher — validates and emits domain events."""

from typing import Any

from core.events.bus import EventBus, get_event_bus
from core.events.types import DomainEvent, EventType
from core.logger import get_logger

logger = get_logger(__name__)


class EventPublisher:
    """Thin wrapper around EventBus for structured publishing."""

    def __init__(self, bus: EventBus | None = None) -> None:
        self._bus = bus or get_event_bus()

    async def publish(
        self,
        event_type: EventType,
        source: str,
        payload: dict[str, Any],
        *,
        aggregate_id: str,
        aggregate_type: str,
        trace_id: str | None = None,
        correlation_id: str | None = None,
        causation_id: str | None = None,
        idempotency_key_override: str | None = None,
    ) -> bool:
        self._validate_payload(payload)
        event = DomainEvent(
            event_type=event_type,
            aggregate_id=aggregate_id,
            aggregate_type=aggregate_type,
            payload=payload,
            correlation_id=correlation_id,
            causation_id=causation_id,
            metadata={
                "source": source,
                "trace_id": trace_id or "",
                "timestamp": payload.get("timestamp", ""),
            },
        )
        logger.info(
            "publisher_emit",
            event_name=event_type.value,
            source=source,
            trace_id=trace_id,
        )
        return await self._bus.publish(
            event,
            idempotency_key_override=idempotency_key_override,
        )

    def _validate_payload(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            raise ValueError("Event payload must be a dict")
