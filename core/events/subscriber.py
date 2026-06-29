"""Event subscriber — typed subscription management."""

from collections.abc import Awaitable, Callable

from core.events.bus import EventBus, get_event_bus
from core.events.types import DomainEvent, EventType
from core.logger import get_logger

logger = get_logger(__name__)

EventCallback = Callable[[DomainEvent], Awaitable[None] | None]


class EventSubscriber:
    """Registers and tracks event handlers on the bus."""

    def __init__(self, bus: EventBus | None = None) -> None:
        self._bus = bus or get_event_bus()
        self._subscriptions: list[tuple[EventType, EventCallback]] = []

    def on(self, event_type: EventType, handler: EventCallback) -> None:
        self._bus.subscribe(event_type, handler)
        self._subscriptions.append((event_type, handler))
        logger.info(
            "subscriber_registered",
            event_type=event_type.value,
            handler=getattr(handler, "__name__", repr(handler)),
        )

    def off(self, event_type: EventType, handler: EventCallback) -> None:
        self._bus.unsubscribe(event_type, handler)
        self._subscriptions = [
            (et, h) for et, h in self._subscriptions if not (et == event_type and h is handler)
        ]

    def unsubscribe_all(self) -> None:
        for event_type, handler in self._subscriptions:
            self._bus.unsubscribe(event_type, handler)
        self._subscriptions.clear()
