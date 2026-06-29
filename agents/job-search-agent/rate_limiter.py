"""Simple in-memory rate limiter for external connector calls."""

import asyncio
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, max_calls: int = 30, window_seconds: float = 60.0) -> None:
        self._max_calls = max_calls
        self._window = window_seconds
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def acquire(self, key: str) -> None:
        while True:
            sleep_for = 0.0
            async with self._lock:
                now = time.monotonic()
                bucket = self._calls[key]
                while bucket and now - bucket[0] > self._window:
                    bucket.popleft()
                if len(bucket) >= self._max_calls:
                    sleep_for = self._window - (now - bucket[0])
                else:
                    bucket.append(now)
                    return
            await asyncio.sleep(max(sleep_for, 0.01))
