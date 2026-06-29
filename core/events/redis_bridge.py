"""Redis pub/sub bridge for cross-process event traceability."""

from __future__ import annotations

import json

from core.config import get_settings
from core.events.types import DomainEvent
from core.logger import get_logger

logger = get_logger(__name__)

CHANNEL = "ai_career_os:events"


class RedisEventBridge:
    """Publishes domain events to Redis for observability and future consumers."""

    def __init__(self, redis_url: str | None = None) -> None:
        self._settings = get_settings()
        self._redis_url = redis_url or self._settings.redis_url
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        import redis.asyncio as redis

        self._client = redis.from_url(self._redis_url, decode_responses=True)
        return self._client

    async def publish(self, event: DomainEvent) -> None:
        try:
            client = self._get_client()
            payload = json.dumps({
                "event_id": event.event_id,
                "event_type": event.event_type.value,
                "aggregate_id": event.aggregate_id,
                "aggregate_type": event.aggregate_type,
                "payload": event.payload,
                "correlation_id": event.correlation_id,
                "metadata": event.metadata,
            })
            await client.publish(CHANNEL, payload)
            await client.lpush(f"{CHANNEL}:log", payload)
            await client.ltrim(f"{CHANNEL}:log", 0, 999)
        except Exception as exc:
            logger.warning("redis_event_publish_failed", error=str(exc))

    async def recent_events(self, limit: int = 50) -> list[dict]:
        try:
            client = self._get_client()
            raw = await client.lrange(f"{CHANNEL}:log", 0, limit - 1)
            return [json.loads(item) for item in raw]
        except Exception:
            return []

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
