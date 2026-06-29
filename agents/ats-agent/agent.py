"""ATS Agent — resume-job matching, keyword extraction, and scoring."""

from __future__ import annotations

from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import (
    ATSBreakdownOutput,
    ATSOptimizerInput,
    ATSOptimizerOutput,
)

from agents.ats_agent.cache import JobEmbeddingCache
from agents.ats_agent.engine import extract_keywords, score_resume
from agents.ats_agent.engine.retry import retry_async
from agents.ats_agent.storage import ATSStore
from agents.resume_agent.schemas import JobDescriptionData
from agents.resume_agent.security import sanitize_job_description
from agents.resume_agent.storage import ResumeStore


class ATSAgent(BaseAgent[ATSOptimizerInput, ATSOptimizerOutput]):
    name = "ats_optimizer_agent"
    version = "2.0.0"

    def __init__(
        self,
        *,
        resume_store: ResumeStore | None = None,
        ats_store: ATSStore | None = None,
        embedding_cache: JobEmbeddingCache | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._resume_store = resume_store or ResumeStore()
        self._ats_store = ats_store or ATSStore()
        self._embedding_cache = embedding_cache or JobEmbeddingCache()

    def validate_input(self, input_data: ATSOptimizerInput) -> None:
        if not input_data.resume_version_id.strip():
            raise ValueError("resume_version_id is required")
        if not input_data.job_id.strip():
            raise ValueError("job_id is required")

    async def execute(
        self,
        input_data: ATSOptimizerInput,
        context: AgentContext,
        memories: list[dict[str, Any]],
    ) -> ATSOptimizerOutput:
        resume_markdown = input_data.resume_markdown
        if not resume_markdown:
            resume_markdown = await self._resume_store.load_markdown(input_data.resume_version_id) or ""

        job = self._resolve_job(input_data, memories)
        job = sanitize_job_description(job)
        self._embedding_cache.get_keywords(job)

        async def _score():
            if not resume_markdown.strip():
                raise ValueError("resume content is required for ATS scoring")
            return score_resume(resume_markdown, job)

        try:
            analysis = await retry_async(_score)
        except Exception as exc:
            await self.emit_event(
                EventType.ATS_FAILED,
                input_data.resume_version_id,
                "ats",
                {"error": str(exc), "job_id": input_data.job_id},
                context,
            )
            raise

        passed = analysis.score >= 85.0
        await self.emit_event(
            EventType.ATS_SCORED,
            input_data.resume_version_id,
            "ats",
            {
                "score": analysis.score,
                "missing_keywords": analysis.missing_keywords,
                "matched_keywords": analysis.matched_keywords,
            },
            context,
        )
        if analysis.suggestions:
            await self.emit_event(
                EventType.ATS_IMPROVEMENT_SUGGESTED,
                input_data.resume_version_id,
                "ats",
                {"suggestions": analysis.suggestions},
                context,
            )
            if analysis.missing_keywords:
                await self.emit_event(
                    EventType.ATS_IMPROVED,
                    input_data.resume_version_id,
                    "ats",
                    {"missing_keywords": analysis.missing_keywords[:5]},
                    context,
                )

        await self._ats_store.store_score(
            resume_id=input_data.resume_version_id,
            job_id=input_data.job_id,
            analysis=analysis,
            job=job,
        )

        return ATSOptimizerOutput(
            score=analysis.score,
            missing_keywords=analysis.missing_keywords,
            passed=passed,
            suggestions=analysis.suggestions,
            breakdown=ATSBreakdownOutput(**analysis.breakdown.model_dump()),
            matched_keywords=analysis.matched_keywords,
        )

    def _resolve_job(
        self,
        input_data: ATSOptimizerInput,
        memories: list[dict[str, Any]],
    ) -> JobDescriptionData:
        if input_data.job_description:
            return JobDescriptionData(**input_data.job_description.model_dump())
        for memory in memories:
            job = memory.get("job_description") or memory.get("content", {}).get("job_description")
            if job:
                return JobDescriptionData(**job)
        extracted = extract_keywords(
            JobDescriptionData(title=input_data.job_id, description=input_data.job_id)
        )
        return JobDescriptionData(
            title=input_data.job_id,
            required_skills=extracted.hard_skills[:5],
            description=" ".join(extracted.all_keywords[:20]),
        )
