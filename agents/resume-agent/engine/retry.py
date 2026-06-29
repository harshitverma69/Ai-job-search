"""Retry helper for transient LLM / IO failures."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def retry_async(
    operation: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    delay_seconds: float = 0.05,
) -> T:
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await operation()
        except Exception as exc:  # noqa: BLE001 — bounded retry surface
            last_error = exc
            if attempt >= max_attempts:
                break
            await asyncio.sleep(delay_seconds * attempt)
    assert last_error is not None
    raise last_error
