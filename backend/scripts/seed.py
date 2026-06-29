"""Seed database with sample data for development."""

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.domain.models import Base, EmploymentType, User, UserProfile, WorkMode


async def seed() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(engine, class_=AsyncSession)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        user = User(
            id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            clerk_id="dev_user_001",
            email="demo@jobagent.dev",
            full_name="Demo User",
        )
        session.add(user)

        profile = UserProfile(
            user_id=user.id,
            desired_titles=["Software Engineer", "Backend Developer", "Full Stack Engineer"],
            skills=["Python", "FastAPI", "PostgreSQL", "React", "Docker", "AWS", "Redis"],
            years_experience=6,
            preferred_locations=["Remote", "San Francisco", "New York"],
            work_mode=WorkMode.REMOTE,
            salary_min=140000,
            salary_max=200000,
            employment_type=EmploymentType.FULL_TIME,
            notice_period_days=30,
            visa_status="Authorized to work in US",
            master_resume={
                "name": "Demo User",
                "email": "demo@jobagent.dev",
                "summary": "Senior software engineer with 6+ years building scalable backend systems.",
                "experience": [
                    {
                        "title": "Senior Software Engineer",
                        "company": "Acme Corp",
                        "duration": "2021 - Present",
                        "description": "Led microservices migration, reduced latency 40%. Built FastAPI services.",
                    },
                    {
                        "title": "Software Engineer",
                        "company": "StartupXYZ",
                        "duration": "2018 - 2021",
                        "description": "Developed React dashboards and Python APIs.",
                    },
                ],
            },
            github_url="https://github.com/demo",
            linkedin_url="https://linkedin.com/in/demo",
            projects=[
                {"name": "Job Agent", "tech": ["FastAPI", "Next.js"], "description": "AI job automation platform"},
            ],
            certifications=[{"name": "AWS Solutions Architect", "year": 2023}],
            languages=["English", "Hindi"],
        )
        session.add(profile)
        await session.commit()
        print("Seed data created. Demo user ID:", user.id)


if __name__ == "__main__":
    asyncio.run(seed())
