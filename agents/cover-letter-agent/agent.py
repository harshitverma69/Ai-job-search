from __future__ import annotations

from typing import Any
from uuid import uuid4

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import CoverLetterInput, CoverLetterOutput

from agents.cover_letter_agent.engine import CoverLetterScorer, TONES, generate_cover_letter
from agents.matching_agent.engine import JobForMatch, JobMatchingScorer, ProfileForMatch
from agents.resume_agent.schemas import JobDescriptionData, UserProfileData


class CoverLetterAgent(BaseAgent[CoverLetterInput, CoverLetterOutput]):
    name = "cover_letter_agent"
    version = "2.0.0"

    def __init__(
        self,
        *,
        scorer: CoverLetterScorer | None = None,
        matcher: JobMatchingScorer | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._scorer = scorer or CoverLetterScorer()
        self._matcher = matcher or JobMatchingScorer()

    async def execute(
        self, input_data: CoverLetterInput, context: AgentContext, memories: list,
    ) -> CoverLetterOutput:
        self.log("execute", job_id=input_data.job_id)

        profile = self._resolve_profile(input_data, memories)
        job = self._resolve_job(input_data, memories)

        match_score, _, _ = self._matcher.compute(
            ProfileForMatch(skills=profile.skills),
            JobForMatch(
                job_id=input_data.job_id,
                title=job.title,
                company=job.company,
                required_skills=job.required_skills,
                nice_to_have_skills=job.nice_to_have,
            ),
        )

        keywords = job.required_skills + job.nice_to_have
        num_versions = input_data.num_versions
        versions: list[dict] = []

        for i in range(num_versions):
            tone = input_data.tone if i == 0 else TONES[i % len(TONES)]
            content = generate_cover_letter(profile, job, tone=tone, match_score=match_score)
            scores = self._scorer.score(content, job.company, job.title, keywords)
            total = round(sum(scores.values()) / max(len(scores), 1), 1)
            versions.append({
                "version": i + 1,
                "tone": tone,
                "content": content,
                "scores": scores,
                "total_score": total,
            })

        best = max(versions, key=lambda v: v["total_score"])
        cover_letter_id = str(uuid4())

        await self.emit_event(
            EventType.COVER_LETTER_CREATED,
            cover_letter_id,
            "cover_letter",
            {
                "job_id": input_data.job_id,
                "selected_version": best["version"],
                "total_score": best["total_score"],
                "tone": best["tone"],
            },
            context,
        )

        return CoverLetterOutput(
            cover_letter_id=cover_letter_id,
            selected_version=best["version"],
            total_score=best["total_score"],
            content=best["content"],
            all_versions=versions,
        )

    def _resolve_profile(
        self,
        input_data: CoverLetterInput,
        memories: list,
    ) -> UserProfileData:
        if input_data.user_profile:
            return UserProfileData(**input_data.user_profile.model_dump())
        for memory in memories:
            profile = memory.get("user_profile") or memory.get("content", {}).get("user_profile")
            if isinstance(profile, dict):
                return UserProfileData(**profile)
        return UserProfileData()

    def _resolve_job(
        self,
        input_data: CoverLetterInput,
        memories: list,
    ) -> JobDescriptionData:
        if input_data.job_description:
            return JobDescriptionData(**input_data.job_description.model_dump())
        for memory in memories:
            job = memory.get("job_description") or memory.get("content", {}).get("job_description")
            if isinstance(job, dict):
                return JobDescriptionData(**job)
        return JobDescriptionData(title=input_data.job_id, company="Company")
