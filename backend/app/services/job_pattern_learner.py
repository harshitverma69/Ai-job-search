import re
from collections import Counter
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Job, MemoryType
from app.repositories.memory_repository import MemoryRepository
from app.services.memory_service import MemoryService

ACTION_VERBS = [
    "led", "built", "designed", "developed", "implemented", "optimized",
    "delivered", "architected", "scaled", "automated", "migrated",
]

CERTIFICATION_KEYWORDS = ["aws", "azure", "gcp", "kubernetes", "pmp", "cissp", "scrum"]


class JobPatternLearner:
    """Continuously analyze job descriptions and learn patterns."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = MemoryRepository(session)
        self.memory = MemoryService(session)

    async def analyze_job(self, job: Job, user_id: str | None = None) -> dict[str, Any]:
        description = job.description.lower()
        skills = (job.required_skills or []) + (job.nice_to_have_skills or [])

        for skill in skills:
            await self.repo.upsert_job_pattern(skill, category="skill", metadata={"source": job.source.value})

        # Extract keywords from description
        tokens = re.findall(r"[A-Za-z+#.]{2,}", description)
        stop = {"the", "and", "for", "with", "you", "our", "will", "have", "this", "that", "are"}
        freq = Counter(t for t in tokens if t not in stop and len(t) > 2)

        for word, count in freq.most_common(15):
            if word not in stop:
                await self.repo.upsert_job_pattern(word, category="keyword", metadata={"count": count})

        for verb in ACTION_VERBS:
            if verb in description:
                await self.repo.upsert_job_pattern(verb, category="action_verb")

        for cert in CERTIFICATION_KEYWORDS:
            if cert in description:
                await self.repo.upsert_job_pattern(cert, category="certification")

        # Update company knowledge
        await self.repo.upsert_company_knowledge(job.company, {
            "preferred_skills": list(set((job.required_skills or []) + (job.nice_to_have_skills or []))),
            "tech_stack": job.required_skills or [],
            "common_keywords": [w for w, _ in freq.most_common(10)],
        })

        if user_id:
            from uuid import UUID
            await self.memory.remember(
                user_id=UUID(user_id),
                memory_type=MemoryType.JOB_DESCRIPTION,
                content={"title": job.title, "company": job.company, "skills": skills},
                summary=f"{job.title} at {job.company}",
                job_id=job.id,
                company=job.company,
            )

        top_patterns = await self.repo.get_top_patterns(20)
        return {
            "skills_learned": skills,
            "top_patterns": [{"skill": p.skill, "frequency": p.frequency, "category": p.category} for p in top_patterns],
        }

    async def get_insights(self) -> dict[str, Any]:
        patterns = await self.repo.get_top_patterns(30)
        by_category: dict[str, list] = {}
        for p in patterns:
            by_category.setdefault(p.category, []).append({"skill": p.skill, "frequency": p.frequency})

        return {
            "most_requested_skills": by_category.get("skill", [])[:10],
            "trending_technologies": by_category.get("keyword", [])[:10],
            "certifications": by_category.get("certification", []),
            "action_verbs": by_category.get("action_verb", []),
        }
