"""Job Search Agent — discovers, normalizes, and stores jobs across platforms."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import JobRecord, JobSearchInput, JobSearchMetadata, JobSearchOutput

from agents.job_search_agent.cache import QueryCache
from agents.job_search_agent.connectors import build_connectors
from agents.job_search_agent.executor import collect_from_connectors
from agents.job_search_agent.pipeline import (
    deduplicate_jobs,
    enrich_jobs,
    filter_jobs,
    normalize_jobs,
)
from agents.job_search_agent.rate_limiter import RateLimiter
from agents.job_search_agent.schemas import PipelineStats, SearchQuery
from agents.job_search_agent.security import sanitize_keywords, sanitize_location
from agents.job_search_agent.storage import JobStore


class JobSearchAgent(BaseAgent[JobSearchInput, JobSearchOutput]):
    name = "job_search_agent"
    version = "1.0.0"

    def __init__(
        self,
        *,
        job_store: JobStore | None = None,
        query_cache: QueryCache | None = None,
        rate_limiter: RateLimiter | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._job_store = job_store or JobStore()
        self._query_cache = query_cache or QueryCache()
        self._rate_limiter = rate_limiter or RateLimiter()

    def validate_input(self, input_data: JobSearchInput) -> None:
        if not input_data.keywords and not input_data.preferred_companies:
            raise ValueError("At least one keyword or preferred company is required")
        if input_data.salary_min is not None and input_data.salary_min < 0:
            raise ValueError("salary_min must be non-negative")

    async def execute(
        self,
        input_data: JobSearchInput,
        context: AgentContext,
        memories: list[dict[str, Any]],
    ) -> JobSearchOutput:
        stats = PipelineStats(started_at=datetime.now(timezone.utc))
        query = SearchQuery(
            keywords=sanitize_keywords(input_data.keywords),
            location=sanitize_location(input_data.location),
            experience_level=input_data.experience_level.strip().lower(),
            remote=input_data.remote,
            salary_min=input_data.salary_min,
            preferred_companies=[c.strip() for c in input_data.preferred_companies if c.strip()],
            limit=input_data.limit,
        )
        cache_key = input_data.model_dump()
        cached = self._query_cache.get(cache_key)
        if cached:
            self.log("cache_hit", query=query.model_dump())
            return JobSearchOutput.model_validate(cached)

        known_fingerprints = await self._known_fingerprints(memories)
        known_fingerprints.update(await self._job_store.load_known_fingerprints())

        connectors = build_connectors(input_data.sources, use_mock=input_data.use_mock_connectors)
        raw_jobs, failures = await collect_from_connectors(
            connectors,
            query,
            rate_limiter=self._rate_limiter,
            on_failure=lambda source, reason: self._emit_source_failed(context, source, reason),
        )
        stats.total_found = len(raw_jobs)
        await self.emit_event(
            EventType.JOB_FOUND,
            context.user_id,
            "job_search",
            {"count": stats.total_found, "sources": input_data.sources},
            context,
        )

        normalized = normalize_jobs(raw_jobs)
        await self.emit_event(
            EventType.JOB_NORMALIZED,
            context.user_id,
            "job_search",
            {"count": len(normalized)},
            context,
        )

        deduplicated, dup_removed = deduplicate_jobs(normalized)
        stats.deduplicated = dup_removed
        await self.emit_event(
            EventType.JOB_DEDUPLICATED,
            context.user_id,
            "job_search",
            {"removed": dup_removed, "remaining": len(deduplicated)},
            context,
        )

        filtered, filtered_removed = filter_jobs(
            deduplicated,
            keywords=query.keywords,
            location=query.location,
            experience_level=query.experience_level,
            remote=query.remote,
            strict_location=input_data.strict_location,
            preferred_companies=query.preferred_companies,
            known_fingerprints=known_fingerprints,
        )
        stats.filtered = filtered_removed
        await self.emit_event(
            EventType.JOB_FILTERED,
            context.user_id,
            "job_search",
            {"removed": filtered_removed, "remaining": len(filtered)},
            context,
        )

        enriched = enrich_jobs(filtered[: query.limit])
        await self.emit_event(
            EventType.JOB_ENRICHED,
            context.user_id,
            "job_search",
            {"count": len(enriched)},
            context,
        )

        stored_ids = await self._job_store.store_jobs(enriched)
        stats.stored = len(stored_ids)
        await self.emit_event(
            EventType.JOB_STORED,
            context.user_id,
            "job_search",
            {"stored": stats.stored, "job_ids": stored_ids},
            context,
        )

        output = JobSearchOutput(
            jobs=[JobRecord(**job.to_job_record()) for job in enriched],
            metadata=JobSearchMetadata(
                total_found=stats.total_found,
                deduplicated=stats.deduplicated,
                filtered=stats.filtered,
            ),
        )
        stats.completed_at = datetime.now(timezone.utc)
        self._query_cache.set(cache_key, output.model_dump())
        self._log_run_summary(input_data, output, stats, failures)
        return output

    async def _known_fingerprints(self, memories: list[dict[str, Any]]) -> set[str]:
        fingerprints: set[str] = set()
        for memory in memories:
            jobs = memory.get("jobs") or memory.get("content", {}).get("jobs", [])
            if isinstance(jobs, list):
                for job in jobs:
                    if not isinstance(job, dict):
                        continue
                    source = str(job.get("source", ""))
                    company = str(job.get("company", "")).lower().strip()
                    title = str(job.get("title", "")).lower().strip()
                    if company and title:
                        fingerprints.add(f"{source}|{company}|{title}")
        return fingerprints

    async def _emit_source_failed(self, context: AgentContext, source: str, reason: str) -> None:
        await self.emit_event(
            EventType.JOB_SOURCE_FAILED,
            context.user_id,
            "job_search",
            {"source": source, "reason": reason},
            context,
        )

    def _log_run_summary(
        self,
        input_data: JobSearchInput,
        output: JobSearchOutput,
        stats: PipelineStats,
        failures: list[dict[str, str]],
    ) -> None:
        status = "PARTIAL" if failures else "SUCCESS"
        self.log(
            "job_search_run",
            query=input_data.model_dump(),
            jobs_found=stats.total_found,
            jobs_after_filter=len(output.jobs),
            duplicates_removed=stats.deduplicated,
            latency_ms=stats.latency_ms,
            run_status=status,
            failures=failures,
        )
