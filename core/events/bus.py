"""In-process async event bus with retry, DLQ, idempotency, and optional Redis fan-out."""

from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from core.config import get_settings
from core.events.dlq import DeadLetterEntry, DeadLetterQueue
from core.events.types import DomainEvent, EventType
from core.logger import get_logger
from core.utils.idempotency import idempotency_key

if TYPE_CHECKING:
    from core.events.redis_bridge import RedisEventBridge

logger = get_logger(__name__)

EventHandler = Callable[[DomainEvent], Awaitable[None] | None]


class EventBus:
    """
    Lightweight internal event bus.
    Publish/subscribe, async handlers, retry, DLQ, idempotency control.
    """

    def __init__(
        self,
        max_retries: int | None = None,
        retry_delay_seconds: float | None = None,
        idempotency_cache_size: int | None = None,
        handler_timeout_seconds: float | None = None,
    ) -> None:
        settings = get_settings()
        self._max_retries = max_retries if max_retries is not None else settings.event_bus_max_retries
        self._retry_delay = (
            retry_delay_seconds
            if retry_delay_seconds is not None
            else settings.event_bus_retry_delay_seconds
        )
        self._idempotency_cache_size = (
            idempotency_cache_size
            if idempotency_cache_size is not None
            else settings.event_bus_idempotency_cache_size
        )
        self._handler_timeout = (
            handler_timeout_seconds
            if handler_timeout_seconds is not None
            else settings.event_bus_handler_timeout_seconds
        )
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._log: list[DomainEvent] = []
        self._dlq = DeadLetterQueue()
        self._processed_keys: set[str] = set()
        self._processed_order: deque[str] = deque()

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)
        logger.info(
            "event_subscribed",
            event_type=event_type.value,
            handler=getattr(handler, "__name__", repr(handler)),
        )

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    async def publish(
        self,
        event: DomainEvent,
        *,
        idempotency_key_override: str | None = None,
        skip_idempotency: bool = False,
    ) -> bool:
        key = idempotency_key_override or self._build_idempotency_key(event)
        if not skip_idempotency and key in self._processed_keys:
            logger.info(
                "event_skipped_idempotent",
                event_id=event.event_id,
                event_type=event.event_type.value,
                idempotency_key=key,
            )
            return False

        self._log.append(event)
        logger.info(
            "event_published",
            event_id=event.event_id,
            event_type=event.event_type.value,
            aggregate_id=event.aggregate_id,
            correlation_id=event.correlation_id,
            trace_id=event.metadata.get("trace_id"),
        )

        handlers = self._handlers.get(event.event_type, [])
        if handlers:
            await asyncio.gather(
                *(self._invoke_with_retry(handler, event) for handler in handlers),
                return_exceptions=False,
            )

        if not skip_idempotency:
            self._mark_processed(key)
        return True

    async def _invoke_with_retry(self, handler: EventHandler, event: DomainEvent) -> None:
        handler_name = getattr(handler, "__name__", repr(handler))
        last_error: Exception | None = None

        for attempt in range(1, self._max_retries + 1):
            try:
                result = handler(event)
                if hasattr(result, "__await__"):
                    await asyncio.wait_for(result, timeout=self._handler_timeout)
                return
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "event_handler_retry",
                    handler=handler_name,
                    event_id=event.event_id,
                    attempt=attempt,
                    max_retries=self._max_retries,
                    error=str(exc),
                )
                if attempt < self._max_retries:
                    await asyncio.sleep(self._retry_delay * attempt)

        assert last_error is not None
        self._dlq.push(
            DeadLetterEntry(
                event=event,
                handler_name=handler_name,
                error=str(last_error),
                attempts=self._max_retries,
                failed_at=datetime.now(timezone.utc),
            )
        )
        logger.error(
            "event_handler_dlq",
            handler=handler_name,
            event_id=event.event_id,
            error=str(last_error),
        )

    def _build_idempotency_key(self, event: DomainEvent) -> str:
        return idempotency_key(
            event.event_type.value,
            event.event_id,
            event.aggregate_id,
            event.correlation_id or "",
        )

    def _mark_processed(self, key: str) -> None:
        if key in self._processed_keys:
            return
        self._processed_keys.add(key)
        self._processed_order.append(key)
        while len(self._processed_order) > self._idempotency_cache_size:
            oldest = self._processed_order.popleft()
            self._processed_keys.discard(oldest)

    def get_event_log(self, limit: int = 1000) -> list[DomainEvent]:
        return self._log[-limit:]

    def get_dlq(self, limit: int = 100) -> list[DeadLetterEntry]:
        return self._dlq.get_entries(limit)

    def dlq_count(self) -> int:
        return self._dlq.count()

    def clear_handlers(self) -> None:
        self._handlers.clear()

    def clear_idempotency_cache(self) -> None:
        self._processed_keys.clear()
        self._processed_order.clear()

    def reset(self) -> None:
        self.clear_handlers()
        self._log.clear()
        self._dlq.clear()
        self.clear_idempotency_cache()


class HybridEventBus(EventBus):
    """In-process bus with Redis fan-out when enabled."""

    def __init__(
        self,
        redis_bridge: RedisEventBridge | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._redis_bridge = redis_bridge

    async def publish(
        self,
        event: DomainEvent,
        *,
        idempotency_key_override: str | None = None,
        skip_idempotency: bool = False,
    ) -> bool:
        result = await super().publish(
            event,
            idempotency_key_override=idempotency_key_override,
            skip_idempotency=skip_idempotency,
        )
        if result and self._redis_bridge is not None:
            await self._redis_bridge.publish(event)
        return result


_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    global _bus
    if _bus is None:
        settings = get_settings()
        if settings.event_bus_use_redis and settings.redis_url:
            try:
                from core.events.redis_bridge import RedisEventBridge

                _bus = HybridEventBus(redis_bridge=RedisEventBridge())
            except Exception:
                logger.warning("redis_event_bus_fallback", reason="using in-process bus")
                _bus = EventBus()
        else:
            _bus = EventBus()
    return _bus


def reset_event_bus() -> None:
    global _bus
    _bus = None
