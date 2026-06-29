"""Async execution framework for parallel agent workloads."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Iterable
from typing import Any, TypeVar

from core.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T")
R = TypeVar("R")


class AsyncExecutor:
    """Non-blocking task runner for agent orchestration."""

    async def run_parallel(self, *coros: Coroutine[Any, Any, T]) -> list[T]:
        if not coros:
            return []
        results = await asyncio.gather(*coros, return_exceptions=False)
        return list(results)

    async def run_with_timeout(
        self,
        coro: Coroutine[Any, Any, T],
        timeout_seconds: float,
    ) -> T:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)

    async def run_batch(
        self,
        items: Iterable[T],
        fn: Callable[[T], Awaitable[R]],
        *,
        batch_size: int = 10,
    ) -> list[R]:
        results: list[R] = []
        batch: list[T] = []
        for item in items:
            batch.append(item)
            if len(batch) >= batch_size:
                batch_results = await self.run_parallel(*(fn(i) for i in batch))
                results.extend(batch_results)
                batch.clear()
        if batch:
            batch_results = await self.run_parallel(*(fn(i) for i in batch))
            results.extend(batch_results)
        return results

    def fire_and_forget(self, coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any]:
        task = asyncio.create_task(coro)
        task.add_done_callback(self._log_task_result)
        return task

    def _log_task_result(self, task: asyncio.Task[Any]) -> None:
        if task.cancelled():
            logger.warning("async_task_cancelled")
            return
        exc = task.exception()
        if exc:
            logger.error("async_task_failed", error=str(exc))


_executor: AsyncExecutor | None = None


def get_async_executor() -> AsyncExecutor:
    global _executor
    if _executor is None:
        _executor = AsyncExecutor()
    return _executor
