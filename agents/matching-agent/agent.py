from __future__ import annotations

from typing import Any

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import JobDescriptionInput, MatchingInput, MatchingOutput, UserProfileInput

from agents.matching_agent.engine import JobForMatch, JobMatchingScorer, ProfileForMatch


class MatchingAgent(BaseAgent[MatchingInput, MatchingOutput]):
    name = "matching_agent"
    version = "2.0.0"

    def __init__(self, *, scorer: JobMatchingScorer | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._scorer = scorer or JobMatchingScorer()

    async def execute(
        self,
        input_data: MatchingInput,
        context: AgentContext,
        memories: list,
    ) -> MatchingOutput:
        self.log("execute", job_count=len(input_data.job_ids))

        profile = self._resolve_profile(input_data, memories)
        jobs = self._resolve_jobs(input_data, memories)

        scores: dict[str, float] = {}
        matches: list[dict] = []

        for job_id in input_data.job_ids:
            job_data = jobs.get(job_id) or JobForMatch(job_id=job_id, title=job_id)
            score, breakdown, explanation = self._scorer.compute(profile, job_data)
            scores[job_id] = score
            matches.append({
                "job_id": job_id,
                "score": score,
                "explanation": explanation,
                "breakdown": breakdown.model_dump(),
            })

        ranked = sorted(input_data.job_ids, key=lambda jid: scores.get(jid, 0.0), reverse=True)
        top_job_id = ranked[0] if ranked else ""
        top_score = scores.get(top_job_id, 0.0) if top_job_id else 0.0

        await self.emit_event(
            EventType.JOB_RANKED,
            context.user_id,
            "matching",
            {"ranked_job_ids": ranked, "top_job_id": top_job_id, "scores": scores},
            context,
        )
        return MatchingOutput(
            matches=matches,
            count=len(ranked),
            ranked_job_ids=ranked,
            top_job_id=top_job_id,
            scores=scores,
            top_score=top_score,
        )

    def _resolve_profile(
        self,
        input_data: MatchingInput,
        memories: list,
    ) -> ProfileForMatch:
        if input_data.user_profile:
            return ProfileForMatch(
                skills=input_data.user_profile.skills,
                years_experience=self._years_from_profile(input_data.user_profile),
                preferred_locations=[],
            )
        for memory in memories:
            profile = memory.get("user_profile") or memory.get("content", {}).get("user_profile")
            if isinstance(profile, dict):
                return ProfileForMatch(
                    skills=profile.get("skills", []),
                    years_experience=int(profile.get("years_experience", 0)),
                    preferred_locations=profile.get("preferred_locations", []),
                    salary_min=profile.get("salary_min"),
                    work_mode=profile.get("work_mode", ""),
                    employment_type=profile.get("employment_type", ""),
                )
        return ProfileForMatch()

    def _resolve_jobs(
        self,
        input_data: MatchingInput,
        memories: list,
    ) -> dict[str, JobForMatch]:
        resolved: dict[str, JobForMatch] = {}
        for idx, job in enumerate(input_data.jobs):
            job_id = input_data.job_ids[idx] if idx < len(input_data.job_ids) else job.title
            resolved[job_id] = JobForMatch(
                job_id=job_id,
                title=job.title,
                company=job.company,
                required_skills=job.required_skills,
                nice_to_have_skills=job.nice_to_have,
            )
        for memory in memories:
            job = memory.get("job_description") or memory.get("content", {}).get("job_description")
            if isinstance(job, dict):
                jid = job.get("title", "unknown")
                resolved[jid] = JobForMatch(
                    job_id=jid,
                    title=job.get("title", ""),
                    company=job.get("company", ""),
                    location=job.get("location", ""),
                    required_skills=job.get("required_skills", []),
                    nice_to_have_skills=job.get("nice_to_have", []),
                )
        return resolved

    @staticmethod
    def _years_from_profile(profile: UserProfileInput) -> int:
        if isinstance(profile.experience, list) and profile.experience:
            return min(len(profile.experience) * 2, 15)
        if isinstance(profile.experience, str) and profile.experience.strip():
            return 3
        return 0
