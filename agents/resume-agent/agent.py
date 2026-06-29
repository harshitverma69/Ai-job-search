"""Resume Agent — generation, optimization, versioning, and export."""

from __future__ import annotations

from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import (
    ATSAnalysisOutput,
    ATSBreakdownOutput,
    JobDescriptionInput,
    ResumeArtifactOutput,
    ResumeBuilderInput,
    ResumeBuilderOutput,
    UserProfileInput,
)

from agents.resume_agent.engine import run_iteration_loop, validate_resume_structure
from agents.resume_agent.engine.retry import retry_async
from agents.resume_agent.export import ResumeExporter
from agents.resume_agent.schemas import JobDescriptionData, ResumeMode, UserProfileData
from agents.resume_agent.security import sanitize_job_description, sanitize_user_profile
from agents.resume_agent.storage import ResumeStore


class ResumeAgent(BaseAgent[ResumeBuilderInput, ResumeBuilderOutput]):
    name = "resume_builder_agent"
    version = "2.0.0"

    def __init__(
        self,
        *,
        resume_store: ResumeStore | None = None,
        exporter: ResumeExporter | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._resume_store = resume_store or ResumeStore()
        self._exporter = exporter or ResumeExporter()

    def validate_input(self, input_data: ResumeBuilderInput) -> None:
        if not input_data.user_id.strip():
            raise ValueError("user_id is required")
        if not input_data.job_id.strip():
            raise ValueError("job_id is required")

    def validate_output(self, output: ResumeBuilderOutput) -> None:
        if not output.resume.content_markdown.strip():
            raise ValueError("resume content_markdown must not be empty")
        errors = validate_resume_structure(output.resume.content_markdown)
        if errors:
            raise ValueError(f"Invalid resume structure: {errors[0]}")

    async def execute(
        self,
        input_data: ResumeBuilderInput,
        context: AgentContext,
        memories: list[dict[str, Any]],
    ) -> ResumeBuilderOutput:
        mode = ResumeMode(input_data.mode.upper()) if input_data.mode else ResumeMode.ITERATE
        profile = self._resolve_profile(input_data, memories)
        job = self._resolve_job(input_data, memories)
        profile = sanitize_user_profile(profile)
        job = sanitize_job_description(job)

        initial_markdown: str | None = None
        if mode == ResumeMode.OPTIMIZE:
            initial_markdown = await self._resume_store.load_markdown(input_data.job_id)
            if not initial_markdown:
                latest = await self._resume_store.get_latest_version(context.user_id, input_data.job_id)
                if latest:
                    initial_markdown = latest.content_markdown

        async def _run_pipeline():
            return await run_iteration_loop(
                profile,
                job,
                mode=mode,
                target_score=input_data.target_ats_score,
                initial_markdown=initial_markdown,
            )

        try:
            result = await retry_async(_run_pipeline)
        except Exception as exc:
            await self.emit_event(
                EventType.RESUME_FAILED,
                input_data.job_id,
                "resume",
                {"error": str(exc), "job_id": input_data.job_id},
                context,
            )
            fallback = await self._fallback_output(context, input_data, profile, job)
            if fallback:
                return fallback
            raise

        pdf_url, docx_url = await self._exporter.export(
            resume_markdown=result.resume.content_markdown,
            resume_id=input_data.job_id,
            version=result.resume.version,
        )
        result.resume.pdf_url = pdf_url
        result.resume.docx_url = docx_url

        resume_version_id = await self._resume_store.store_version(
            user_id=context.user_id,
            job_id=input_data.job_id,
            resume=result.resume,
            analysis=result.ats_analysis,
            profile_summary=profile.summary,
        )

        await self.emit_event(
            EventType.RESUME_GENERATED,
            resume_version_id or input_data.job_id,
            "resume",
            {
                "job_id": input_data.job_id,
                "version": result.resume.version,
                "mode": mode.value,
            },
            context,
        )
        if result.iterations > 0:
            await self.emit_event(
                EventType.RESUME_OPTIMIZED,
                resume_version_id or input_data.job_id,
                "resume",
                {"iterations": result.iterations, "score": result.ats_analysis.score},
                context,
            )
        if result.ats_analysis.score >= input_data.target_ats_score:
            await self.emit_event(
                EventType.RESUME_FINALIZED,
                resume_version_id or input_data.job_id,
                "resume",
                {"score": result.ats_analysis.score, "pdf_url": pdf_url, "docx_url": docx_url},
                context,
            )

        analysis_output = ATSAnalysisOutput(
            score=result.ats_analysis.score,
            breakdown=ATSBreakdownOutput(**result.ats_analysis.breakdown.model_dump()),
            matched_keywords=result.ats_analysis.matched_keywords,
            missing_keywords=result.ats_analysis.missing_keywords,
            suggestions=result.ats_analysis.suggestions,
        )
        return ResumeBuilderOutput(
            resume_version_id=resume_version_id or input_data.job_id,
            disk_path=pdf_url,
            ats_score=result.ats_analysis.score,
            resume=ResumeArtifactOutput(**result.resume.model_dump()),
            ats_analysis=analysis_output,
            iterations=result.iterations,
        )

    def _resolve_profile(
        self,
        input_data: ResumeBuilderInput,
        memories: list[dict[str, Any]],
    ) -> UserProfileData:
        if input_data.user_profile:
            return UserProfileData(**input_data.user_profile.model_dump())
        for memory in memories:
            profile = memory.get("user_profile") or memory.get("content", {}).get("user_profile")
            if profile:
                return UserProfileData(**profile)
        return UserProfileData()

    def _resolve_job(
        self,
        input_data: ResumeBuilderInput,
        memories: list[dict[str, Any]],
    ) -> JobDescriptionData:
        if input_data.job_description:
            return JobDescriptionData(**input_data.job_description.model_dump())
        for memory in memories:
            job = memory.get("job_description") or memory.get("content", {}).get("job_description")
            if job:
                return JobDescriptionData(**job)
        return JobDescriptionData(title=input_data.job_id)

    async def _fallback_output(
        self,
        context: AgentContext,
        input_data: ResumeBuilderInput,
        profile: UserProfileData,
        job: JobDescriptionData,
    ) -> ResumeBuilderOutput | None:
        latest = await self._resume_store.get_latest_version(context.user_id, input_data.job_id)
        if latest is None or not latest.content_markdown:
            return None
        return ResumeBuilderOutput(
            resume_version_id=str(getattr(latest, "id", input_data.job_id)),
            disk_path=latest.pdf_url,
            ats_score=float(latest.ats_score or 0.0),
            resume=ResumeArtifactOutput(
                content_markdown=latest.content_markdown,
                pdf_url=latest.pdf_url,
                docx_url=latest.docx_url,
                version=latest.version,
            ),
            ats_analysis=ATSAnalysisOutput(score=float(latest.ats_score or 0.0)),
            iterations=0,
        )
