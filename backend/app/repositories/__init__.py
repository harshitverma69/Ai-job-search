from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models import (
    Application,
    Job,
    JobMatchScore,
    Notification,
    SkillGapAnalysis,
    User,
    UserProfile,
)
from app.domain.schemas import NormalizedJob, UserProfileCreate


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_clerk_id(self, clerk_id: str) -> User | None:
        result = await self.session.execute(select(User).where(User.clerk_id == clerk_id))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def create(self, clerk_id: str, email: str, full_name: str | None = None) -> User:
        user = User(clerk_id=clerk_id, email=email, full_name=full_name)
        self.session.add(user)
        await self.session.flush()
        return user


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> UserProfile | None:
        result = await self.session.execute(select(UserProfile).where(UserProfile.user_id == user_id))
        return result.scalar_one_or_none()

    async def upsert(self, user_id: UUID, data: UserProfileCreate) -> UserProfile:
        profile = await self.get_by_user_id(user_id)
        payload = data.model_dump()
        if profile is None:
            profile = UserProfile(user_id=user_id, **payload)
            self.session.add(profile)
        else:
            for key, value in payload.items():
                setattr(profile, key, value)
        await self.session.flush()
        return profile


class JobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, job_id: UUID) -> Job | None:
        result = await self.session.execute(select(Job).where(Job.id == job_id))
        return result.scalar_one_or_none()

    async def get_by_external(self, source: str, external_id: str) -> Job | None:
        result = await self.session.execute(
            select(Job).where(Job.source == source, Job.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, normalized: NormalizedJob) -> Job:
        existing = await self.get_by_external(normalized.source.value, normalized.external_id)
        payload = normalized.model_dump()
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            await self.session.flush()
            return existing
        job = Job(**payload)
        self.session.add(job)
        await self.session.flush()
        return job

    async def list_recent(self, limit: int = 50) -> list[Job]:
        result = await self.session.execute(select(Job).order_by(Job.created_at.desc()).limit(limit))
        return list(result.scalars().all())


class ApplicationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, application_id: UUID) -> Application | None:
        result = await self.session.execute(
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.id == application_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        status: str | None = None,
        search: str | None = None,
    ) -> list[Application]:
        query = (
            select(Application)
            .options(selectinload(Application.job))
            .where(Application.user_id == user_id)
            .order_by(Application.updated_at.desc())
        )
        if status:
            query = query.where(Application.status == status)
        result = await self.session.execute(query)
        applications = list(result.scalars().all())
        if search:
            needle = search.lower()
            applications = [
                app
                for app in applications
                if app.job and (needle in app.job.title.lower() or needle in app.job.company.lower())
            ]
        return applications

    async def create(self, user_id: UUID, job_id: UUID, **kwargs) -> Application:
        application = Application(user_id=user_id, job_id=job_id, **kwargs)
        self.session.add(application)
        await self.session.flush()
        return application

    async def update(self, application: Application, **kwargs) -> Application:
        for key, value in kwargs.items():
            if value is not None:
                setattr(application, key, value)
        await self.session.flush()
        return application


class MatchScoreRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, user_id: UUID, job_id: UUID, score_data: dict) -> JobMatchScore:
        score = JobMatchScore(user_id=user_id, job_id=job_id, **score_data)
        self.session.add(score)
        await self.session.flush()
        return score

    async def get_latest(self, user_id: UUID, job_id: UUID) -> JobMatchScore | None:
        result = await self.session.execute(
            select(JobMatchScore)
            .where(JobMatchScore.user_id == user_id, JobMatchScore.job_id == job_id)
            .order_by(JobMatchScore.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


class SkillGapRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, user_id: UUID, job_id: UUID, data: dict) -> SkillGapAnalysis:
        analysis = SkillGapAnalysis(user_id=user_id, job_id=job_id, **data)
        self.session.add(analysis)
        await self.session.flush()
        return analysis


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: UUID, unread_only: bool = False) -> list[Notification]:
        query = select(Notification).where(Notification.user_id == user_id).order_by(
            Notification.created_at.desc()
        )
        if unread_only:
            query = query.where(Notification.is_read.is_(False))
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def create(self, user_id: UUID, title: str, body: str, notification_type: str, **kwargs) -> Notification:
        notification = Notification(
            user_id=user_id,
            title=title,
            body=body,
            notification_type=notification_type,
            extra_data=kwargs.get("extra_data", {}),
        )
        self.session.add(notification)
        await self.session.flush()
        return notification
