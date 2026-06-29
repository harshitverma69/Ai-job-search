from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tracking import LangfuseTracker
from app.core.config import get_settings
from app.domain.models import Job, MemoryType, UserProfile
from app.repositories.memory_repository import MemoryRepository
from app.services.evaluation_pipeline import EvaluationPipeline
from app.services.memory_service import MemoryService
from app.services import CoverLetterService, JobMatchingService


class CoverLetterOptimizer:
    """Generate multiple cover letter versions, score, and select the best."""

    TONES = ["professional", "confident", "friendly", "bold", "executive"]

    def __init__(self, session: AsyncSession) -> None:
        self.settings = get_settings()
        self.session = session
        self.cover_service = CoverLetterService()
        self.evaluator = EvaluationPipeline()
        self.memory = MemoryService(session)
        self.repo = MemoryRepository(session)

    async def generate_optimized(
        self,
        user_id: UUID,
        profile: UserProfile,
        job: Job,
        num_versions: int | None = None,
    ) -> dict:
        n = num_versions or self.settings.cover_letter_versions

        # Recall prior cover letters — reuse patterns
        prior = await self.memory.recall(
            user_id=user_id,
            query=f"cover letter {job.company} {job.title}",
            memory_types=[MemoryType.COVER_LETTER],
            company=job.company,
        )

        company_knowledge = await self.repo.get_company_knowledge(job.company)
        company_context = ""
        if company_knowledge:
            company_context = (
                f"Preferred skills: {company_knowledge.preferred_skills}. "
                f"Common keywords: {company_knowledge.common_keywords}"
            )

        match_score, _, _ = JobMatchingService().compute(profile, job)
        candidate_name = getattr(getattr(profile, "user", None), "full_name", None)
        candidate_email = getattr(getattr(profile, "user", None), "email", None)

        versions: list[dict] = []
        keywords = (job.required_skills or []) + (job.nice_to_have_skills or [])

        for i in range(n):
            tone = self.TONES[i % len(self.TONES)]
            result = await self.cover_service.generate(
                profile,
                job,
                tone=tone,
                match_score=match_score,
                company_context=company_context,
                candidate_name=candidate_name,
                candidate_email=candidate_email,
            )
            content = result["content"]

            scores = self.evaluator.score_cover_letter(content, job.company, job.title, keywords)
            total = round(sum(scores.values()) / len(scores), 1)

            version = await self.repo.save_cover_letter_version(
                user_id=user_id,
                job_id=job.id,
                version_number=i + 1,
                content=content,
                scores=scores,
                total_score=total,
                is_selected=False,
            )
            versions.append({
                "version": i + 1,
                "tone": tone,
                "content": content,
                "scores": scores,
                "total_score": total,
                "id": str(version.id),
            })

        best = max(versions, key=lambda v: v["total_score"])
        await self.repo.save_cover_letter_version(
            user_id=user_id,
            job_id=job.id,
            version_number=best["version"],
            content=best["content"],
            scores=best["scores"],
            total_score=best["total_score"],
            is_selected=True,
        )

        quality = self.evaluator.evaluate_cover_letter(best["content"], job.company, job.title, keywords)
        await self.repo.save_quality_evaluation(user_id, {
            "output_type": "cover_letter",
            "resource_id": str(job.id),
            "checks": quality["checks"],
            "passed": quality["overall_score"] >= 65,
            "overall_score": quality["overall_score"],
            "issues": quality["issues"],
        })

        await self.memory.remember(
            user_id=user_id,
            memory_type=MemoryType.COVER_LETTER,
            content={"selected": best, "all_versions": len(versions)},
            summary=f"Cover letter v{best['version']} for {job.title} at {job.company} — score {best['total_score']}",
            job_id=job.id,
            company=job.company,
        )

        return {
            "selected_version": best,
            "all_versions": versions,
            "prior_memories_used": prior["has_prior_work"],
            "quality_evaluation": quality,
        }
