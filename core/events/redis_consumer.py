"""Redis pub/sub consumer — ingests cross-process events into the local event bus."""

from __future__ import annotations

import asyncio
import json
from typing import TYPE_CHECKING

from core.config import get_settings
from core.events.redis_bridge import CHANNEL
from core.events.types import DomainEvent, EventType
from core.logger import get_logger

if TYPE_CHECKING:
    from core.events.bus import EventBus

logger = get_logger(__name__)


class RedisEventConsumer:
    """Subscribe to Redis event channel and dispatch into the in-process bus."""

    def __init__(
        self,
        bus: EventBus,
        redis_url: str | None = None,
        channel: str = CHANNEL,
    ) -> None:
        self._settings = get_settings()
        self._bus = bus
        self._redis_url = redis_url or self._settings.redis_url
        self._channel = channel
        self._client = None
        self._pubsub = None
        self._task: asyncio.Task | None = None
        self._running = False

    @staticmethod
    def deserialize(payload: str) -> DomainEvent:
        data = json.loads(payload)
        return DomainEvent(
            event_id=data["event_id"],
            event_type=EventType(data["event_type"]),
            aggregate_id=data["aggregate_id"],
            aggregate_type=data["aggregate_type"],
            payload=data.get("payload") or {},
            metadata=data.get("metadata") or {},
            correlation_id=data.get("correlation_id"),
            causation_id=data.get("causation_id"),
            version=int(data.get("version", 1)),
        )

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._listen(), name="redis-event-consumer")

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self._pubsub is not None:
            await self._pubsub.unsubscribe(self._channel)
            await self._pubsub.aclose()
            self._pubsub = None
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _listen(self) -> None:
        import redis.asyncio as redis

        try:
            self._client = redis.from_url(self._redis_url, decode_responses=True)
            self._pubsub = self._client.pubsub()
            await self._pubsub.subscribe(self._channel)
            logger.info("redis_event_consumer_started", channel=self._channel)

            while self._running:
                message = await self._pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )
                if not self._running:
                    break
                if message is None or message.get("type") != "message":
                    await asyncio.sleep(0.05)
                    continue
                await self._handle_message(message.get("data", ""))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("redis_event_consumer_stopped", error=str(exc))
        finally:
            logger.info("redis_event_consumer_closed", channel=self._channel)

    async def _handle_message(self, raw: str) -> None:
        try:
            event = self.deserialize(raw)
            await self._bus.publish(event)
        except Exception as exc:
            logger.warning("redis_event_consume_failed", error=str(exc))
