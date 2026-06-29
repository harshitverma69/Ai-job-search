from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import (
    AgentMemory,
    CompanyKnowledge,
    CoverLetterVersion,
    JobPattern,
    MemoryType,
    QualityEvaluation,
    RecruiterFeedback,
    ReflectionReport,
    ResumeVersion,
)


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def store(
        self,
        user_id: UUID,
        memory_type: MemoryType,
        content: dict,
        summary: str | None = None,
        job_id: UUID | None = None,
        company: str | None = None,
        resource_id: str | None = None,
        vector_id: str | None = None,
    ) -> AgentMemory:
        memory = AgentMemory(
            user_id=user_id,
            memory_type=memory_type,
            content=content,
            summary=summary,
            job_id=job_id,
            company=company,
            resource_id=resource_id,
            vector_id=vector_id,
        )
        self.session.add(memory)
        await self.session.flush()
        return memory

    async def retrieve(
        self,
        user_id: UUID,
        memory_types: list[MemoryType] | None = None,
        company: str | None = None,
        job_id: UUID | None = None,
        limit: int = 20,
    ) -> list[AgentMemory]:
        query = select(AgentMemory).where(AgentMemory.user_id == user_id)
        if memory_types:
            query = query.where(AgentMemory.memory_type.in_(memory_types))
        if company:
            query = query.where(AgentMemory.company.ilike(f"%{company}%"))
        if job_id:
            query = query.where(AgentMemory.job_id == job_id)
        query = query.order_by(AgentMemory.created_at.desc()).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def save_resume_version(
        self,
        user_id: UUID,
        job_id: UUID,
        version_number: int,
        content: dict,
        ats_score: float | None,
        changelog: list,
        improvement_delta: float | None = None,
        is_final: bool = False,
        application_id: UUID | None = None,
    ) -> ResumeVersion:
        version = ResumeVersion(
            user_id=user_id,
            job_id=job_id,
            application_id=application_id,
            version_number=version_number,
            content=content,
            ats_score=ats_score,
            changelog=changelog,
            improvement_delta=improvement_delta,
            is_final=is_final,
        )
        self.session.add(version)
        await self.session.flush()
        return version

    async def get_resume_versions(self, user_id: UUID, job_id: UUID) -> list[ResumeVersion]:
        result = await self.session.execute(
            select(ResumeVersion)
            .where(ResumeVersion.user_id == user_id, ResumeVersion.job_id == job_id)
            .order_by(ResumeVersion.version_number)
        )
        return list(result.scalars().all())

    async def save_cover_letter_version(
        self,
        user_id: UUID,
        job_id: UUID,
        version_number: int,
        content: str,
        scores: dict,
        total_score: float,
        is_selected: bool = False,
    ) -> CoverLetterVersion:
        if is_selected:
            await self.session.execute(
                update(CoverLetterVersion)
                .where(CoverLetterVersion.user_id == user_id, CoverLetterVersion.job_id == job_id)
                .values(is_selected=False)
            )
        version = CoverLetterVersion(
            user_id=user_id,
            job_id=job_id,
            version_number=version_number,
            content=content,
            scores=scores,
            total_score=total_score,
            is_selected=is_selected,
        )
        self.session.add(version)
        await self.session.flush()
        return version

    async def save_reflection(self, user_id: UUID, data: dict) -> ReflectionReport:
        report = ReflectionReport(user_id=user_id, **data)
        self.session.add(report)
        await self.session.flush()
        return report

    async def upsert_job_pattern(self, skill: str, category: str = "skill", metadata: dict | None = None) -> JobPattern:
        result = await self.session.execute(select(JobPattern).where(JobPattern.skill == skill.lower()))
        pattern = result.scalar_one_or_none()
        if pattern:
            pattern.frequency += 1
            if metadata:
                pattern.pattern_metadata = {**pattern.pattern_metadata, **metadata}
        else:
            pattern = JobPattern(skill=skill.lower(), category=category, pattern_metadata=metadata or {})
            self.session.add(pattern)
        await self.session.flush()
        return pattern

    async def get_top_patterns(self, limit: int = 20) -> list[JobPattern]:
        result = await self.session.execute(
            select(JobPattern).order_by(JobPattern.frequency.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def save_recruiter_feedback(self, user_id: UUID, data: dict) -> RecruiterFeedback:
        feedback = RecruiterFeedback(user_id=user_id, **data)
        self.session.add(feedback)
        await self.session.flush()
        return feedback

    async def upsert_company_knowledge(self, company_name: str, updates: dict) -> CompanyKnowledge:
        result = await self.session.execute(
            select(CompanyKnowledge).where(CompanyKnowledge.company_name == company_name)
        )
        company = result.scalar_one_or_none()
        if company:
            for key, value in updates.items():
                if hasattr(company, key) and value is not None:
                    setattr(company, key, value)
        else:
            company = CompanyKnowledge(company_name=company_name, **updates)
            self.session.add(company)
        await self.session.flush()
        return company

    async def get_company_knowledge(self, company_name: str) -> CompanyKnowledge | None:
        result = await self.session.execute(
            select(CompanyKnowledge).where(CompanyKnowledge.company_name == company_name)
        )
        return result.scalar_one_or_none()

    async def save_quality_evaluation(self, user_id: UUID, data: dict) -> QualityEvaluation:
        evaluation = QualityEvaluation(user_id=user_id, **data)
        self.session.add(evaluation)
        await self.session.flush()
        return evaluation
