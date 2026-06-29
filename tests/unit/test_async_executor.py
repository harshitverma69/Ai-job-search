import pytest

from core.execution import AsyncExecutor


@pytest.mark.asyncio
async def test_run_parallel():
    executor = AsyncExecutor()

    async def task(n: int) -> int:
        return n * 2

    results = await executor.run_parallel(task(1), task(2), task(3))
    assert results == [2, 4, 6]


@pytest.mark.asyncio
async def test_run_batch():
    executor = AsyncExecutor()

    async def double(n: int) -> int:
        return n * 2

    results = await executor.run_batch([1, 2, 3, 4, 5], double, batch_size=2)
    assert results == [2, 4, 6, 8, 10]


@pytest.mark.asyncio
async def test_run_with_timeout():
    executor = AsyncExecutor()

    async def quick() -> str:
        return "ok"

    result = await executor.run_with_timeout(quick(), timeout_seconds=1.0)
    assert result == "ok"
