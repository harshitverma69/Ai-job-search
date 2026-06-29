"""Parallel async connector execution with retry and partial failure handling."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.rate_limiter import RateLimiter
from agents.job_search_agent.schemas import RawJob, SearchQuery


async def collect_from_connectors(
    connectors: list[BaseJobConnector],
    query: SearchQuery,
    *,
    rate_limiter: RateLimiter | None = None,
    on_failure: Callable[[str, str], Awaitable[None]] | None = None,
) -> tuple[list[RawJob], list[dict[str, str]]]:
    if not connectors:
        return [], []

    limiter = rate_limiter or RateLimiter()
    failures: list[dict[str, str]] = []

    async def _run(connector: BaseJobConnector) -> list[RawJob]:
        await limiter.acquire(connector.source_name)
        try:
            return await connector.search_jobs_with_retry(query)
        except Exception as exc:
            failures.append({"source": connector.source_name, "reason": str(exc)})
            if on_failure:
                await on_failure(connector.source_name, str(exc))
            return []

    batches = await asyncio.gather(*(_run(connector) for connector in connectors))
    raw_jobs: list[RawJob] = []
    for batch in batches:
        raw_jobs.extend(batch)
    return raw_jobs, failures
