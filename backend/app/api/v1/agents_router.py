from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentRole
from app.agents.registry import build_orchestrator, get_agent_roles
from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.repositories import JobRepository, ProfileRepository
from app.services.memory_service import MemoryService
from app.services.recruiter_feedback_learner import RecruiterFeedbackLearner

router = APIRouter(prefix="/agents", tags=["Self-Improving Agents"])

_orchestrator = build_orchestrator()


class ImprovedResumeRequest(BaseModel):
    job_id: UUID


class OptimizedCoverLetterRequest(BaseModel):
    job_id: UUID
    versions: int = Field(default=3, ge=1, le=5)


class RecruiterFeedbackRequest(BaseModel):
    application_id: UUID
    company: str
    message: str
    resume_version_id: UUID | None = None


class MemoryRecallRequest(BaseModel):
    query: str
    company: str | None = None
    job_id: UUID | None = None
    limit: int = 10


@router.get("/roles")
async def list_agent_roles():
    return {"agents": get_agent_roles()}


@router.post("/resume/improve")
async def generate_improved_resume(
    payload: ImprovedResumeRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Continuous improvement loop — generate, score, rewrite until ATS target."""
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(payload.job_id)
    if not profile or not job:
        return {"error": "Profile or job not found"}

    # Learn from job description first
    await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.JOB_SEARCH,
        task_type="learn_from_job",
        payload={"session": db, "job": job, "user_id": str(user_id)},
    ))

    response = await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.RESUME,
        task_type="generate_improved",
        payload={"session": db, "user_id": str(user_id), "profile": profile, "job": job},
    ))
    return response.data if response.success else {"errors": response.errors}


@router.post("/cover-letter/optimize")
async def optimize_cover_letter(
    payload: OptimizedCoverLetterRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Generate multiple cover letter versions and select the best."""
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(payload.job_id)
    if not profile or not job:
        return {"error": "Profile or job not found"}

    response = await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.COVER_LETTER,
        task_type="generate_optimized",
        payload={"session": db, "user_id": str(user_id), "profile": profile, "job": job},
    ))
    return response.data if response.success else {"errors": response.errors}


@router.post("/memory/recall")
async def recall_memories(
    payload: MemoryRecallRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    memory = MemoryService(db)
    return await memory.recall(
        user_id=user_id,
        query=payload.query,
        company=payload.company,
        job_id=payload.job_id,
        limit=payload.limit,
    )


@router.get("/patterns/insights")
async def job_pattern_insights(db: AsyncSession = Depends(get_db)):
    response = await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.JOB_SEARCH,
        task_type="get_insights",
        payload={"session": db},
    ))
    return response.data if response.success else {"errors": response.errors}


@router.post("/feedback/recruiter")
async def process_recruiter_feedback(
    payload: RecruiterFeedbackRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    learner = RecruiterFeedbackLearner(db)
    return await learner.process_feedback(
        user_id=user_id,
        application_id=payload.application_id,
        company=payload.company,
        message=payload.message,
        resume_version_id=payload.resume_version_id,
    )


@router.get("/company/{company_name}/knowledge")
async def get_company_knowledge(company_name: str, db: AsyncSession = Depends(get_db)):
    from app.repositories.memory_repository import MemoryRepository
    company = await MemoryRepository(db).get_company_knowledge(company_name)
    if not company:
        return {"company": company_name, "found": False}
    return {
        "company": company.company_name,
        "preferred_skills": company.preferred_skills,
        "tech_stack": company.tech_stack,
        "common_keywords": company.common_keywords,
        "interview_patterns": company.interview_patterns,
        "successful_patterns": company.successful_patterns,
        "stats": {
            "applications": company.application_count,
            "interviews": company.interview_count,
            "offers": company.offer_count,
        },
    }


@router.post("/code-review")
async def run_code_review():
    response = await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.CODE_REVIEW,
        task_type="review",
        payload={"path": "app/"},
    ))
    return response.data if response.success else {"review": response.data, "warnings": response.errors}


@router.post("/testing/suggest")
async def suggest_tests():
    response = await _orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.TESTING,
        task_type="suggest_tests",
        payload={"module": "app/services/"},
    ))
    return response.data
