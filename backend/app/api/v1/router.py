from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id
from app.connectors.base import CONNECTOR_REGISTRY, get_connector
from app.core.database import get_db
from app.domain.models import ApplicationStatus
from app.domain.schemas import (
    ApplicationAnalytics,
    ApplicationCreate,
    ApplicationResponse,
    ApplicationUpdate,
    ATSAnalysisResponse,
    AutoApplyRequest,
    AutoApplyResponse,
    CoverLetterRequest,
    CoverLetterResponse,
    InterviewPrepResponse,
    JobMatchResponse,
    JobResponse,
    JobSearchRequest,
    NotificationResponse,
    OutreachMessageResponse,
    OutreachRequest,
    ResumeGenerateRequest,
    SkillGapResponse,
    UserCreate,
    UserProfileCreate,
    UserProfileResponse,
    UserResponse,
)
from app.repositories import (
    ApplicationRepository,
    JobRepository,
    MatchScoreRepository,
    NotificationRepository,
    ProfileRepository,
    SkillGapRepository,
    UserRepository,
)
from app.services import (
    ATSService,
    CoverLetterService,
    InterviewPrepService,
    JobMatchingService,
    OutreachService,
    ResumeService,
    SkillGapService,
)
from app.services.document_generator import DocumentGenerator
from app.automation.auto_apply import AutoApplyService
from app.ai.tracking import LangfuseTracker
from app.services.vector_store import VectorStore

router = APIRouter()


# ── Users & Profile ──────────────────────────────────────────

@router.post("/users", response_model=UserResponse)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    existing = await repo.get_by_clerk_id(payload.clerk_id)
    if existing:
        return existing
    return await repo.create(payload.clerk_id, payload.email, payload.full_name)


@router.get("/profile", response_model=UserProfileResponse)
async def get_profile(user_id: UUID = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("/profile", response_model=UserProfileResponse)
async def upsert_profile(
    payload: UserProfileCreate,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await ProfileRepository(db).upsert(user_id, payload)


# ── Job Search ───────────────────────────────────────────────

@router.post("/jobs/search", response_model=list[JobResponse])
async def search_jobs(payload: JobSearchRequest, db: AsyncSession = Depends(get_db)):
    job_repo = JobRepository(db)
    sources = payload.sources or list(CONNECTOR_REGISTRY.keys())
    all_jobs = []

    for source in sources:
        connector = get_connector(source.value if hasattr(source, "value") else str(source))
        normalized = await connector.search(payload.titles, payload.locations, payload.limit)
        for job in normalized:
            saved = await job_repo.upsert(job)
            all_jobs.append(saved)

            # Index in vector store
            try:
                embedding = await LangfuseTracker.embed(f"{job.title} {job.company} {job.description[:500]}")
                VectorStore().upsert_job(str(saved.id), embedding, {"title": job.title, "company": job.company})
            except Exception:
                pass

    return all_jobs[: payload.limit]


@router.get("/jobs", response_model=list[JobResponse])
async def list_jobs(limit: int = Query(50, ge=1, le=200), db: AsyncSession = Depends(get_db)):
    return await JobRepository(db).list_recent(limit)


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: UUID, db: AsyncSession = Depends(get_db)):
    job = await JobRepository(db).get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


# ── Matching ─────────────────────────────────────────────────

@router.get("/jobs/{job_id}/match", response_model=JobMatchResponse)
async def match_job(
    job_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(job_id)
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    matcher = JobMatchingService()
    overall, breakdown, explanation = matcher.compute(profile, job)
    await MatchScoreRepository(db).save(
        user_id,
        job_id,
        {
            "overall_score": overall,
            "skill_score": breakdown.skill_overlap,
            "experience_score": breakdown.experience_fit,
            "location_score": breakdown.location_preference,
            "salary_score": breakdown.salary_fit,
            "explanation": explanation,
            "breakdown": breakdown.model_dump(),
        },
    )
    return JobMatchResponse(job_id=job_id, overall_score=overall, breakdown=breakdown, explanation=explanation)


# ── Resume & ATS ─────────────────────────────────────────────

@router.post("/resume/generate")
async def generate_resume(
    payload: ResumeGenerateRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(payload.job_id)
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    resume_service = ResumeService()
    tailored = await resume_service.generate_tailored_resume(profile, job)
    master = profile.master_resume or {}
    doc_content = {**master, **tailored}

    generator = DocumentGenerator()
    files = {}
    if payload.format in ("pdf", "both"):
        files["pdf"] = generator.generate_pdf(doc_content, f"{user_id}-{payload.job_id}")
    if payload.format in ("docx", "both"):
        files["docx"] = generator.generate_docx(doc_content, f"{user_id}-{payload.job_id}")

    return {"resume": tailored, "files": files}


@router.post("/resume/ats-analyze", response_model=ATSAnalysisResponse)
async def analyze_ats(
    job_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(job_id)
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    resume_service = ResumeService()
    tailored = await resume_service.generate_tailored_resume(profile, job)
    result = await ATSService().analyze(tailored, job)
    return ATSAnalysisResponse(**result)


@router.post("/cover-letter/generate", response_model=CoverLetterResponse)
async def generate_cover_letter(
    payload: CoverLetterRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(payload.job_id)
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")
    result = await CoverLetterService().generate(profile, job, payload.tone)
    return CoverLetterResponse(**result)


# ── Applications ─────────────────────────────────────────────

@router.get("/applications", response_model=list[ApplicationResponse])
async def list_applications(
    status: ApplicationStatus | None = None,
    search: str | None = None,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    apps = await ApplicationRepository(db).list_for_user(user_id, status.value if status else None, search)
    return apps


@router.post("/applications", response_model=ApplicationResponse)
async def create_application(
    payload: ApplicationCreate,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await ApplicationRepository(db).create(
        user_id, payload.job_id, status=payload.status, notes=payload.notes, reminder_at=payload.reminder_at
    )


@router.patch("/applications/{application_id}", response_model=ApplicationResponse)
async def update_application(
    application_id: UUID,
    payload: ApplicationUpdate,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    repo = ApplicationRepository(db)
    app = await repo.get_by_id(application_id)
    if not app or app.user_id != user_id:
        raise HTTPException(status_code=404, detail="Application not found")
    return await repo.update(app, **payload.model_dump(exclude_unset=True))


@router.get("/applications/analytics", response_model=ApplicationAnalytics)
async def application_analytics(
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    apps = await ApplicationRepository(db).list_for_user(user_id)
    by_status: dict[str, int] = {}
    for app in apps:
        by_status[app.status.value] = by_status.get(app.status.value, 0) + 1
    return ApplicationAnalytics(
        total=len(apps),
        by_status=by_status,
        avg_match_score=0.0,
        applications_this_week=len(apps),
    )


# ── Outreach ─────────────────────────────────────────────────

@router.post("/outreach/generate", response_model=list[OutreachMessageResponse])
async def generate_outreach(
    payload: OutreachRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    app_repo = ApplicationRepository(db)
    application = await app_repo.get_by_id(payload.application_id)
    if not application or application.user_id != user_id:
        raise HTTPException(status_code=404, detail="Application not found")

    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = application.job
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    messages = await OutreachService().generate_messages(profile, job, payload.message_types)
    from app.domain.models import OutreachMessage

    saved = []
    for msg in messages:
        record = OutreachMessage(
            application_id=application.id,
            message_type=msg["message_type"],
            subject=msg.get("subject"),
            body=msg["body"],
        )
        db.add(record)
        saved.append(record)
    await db.flush()
    return saved


# ── Auto Apply ───────────────────────────────────────────────

@router.post("/auto-apply", response_model=AutoApplyResponse)
async def auto_apply(
    payload: AutoApplyRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    app_repo = ApplicationRepository(db)
    application = await app_repo.get_by_id(payload.application_id)
    if not application or application.user_id != user_id:
        raise HTTPException(status_code=404, detail="Application not found")

    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = application.job
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    result = await AutoApplyService().apply(application, job, profile, approve=payload.approve)
    application.auto_apply_log = result["log"]
    if result["status"] == "submitted":
        from datetime import datetime, timezone
        from app.domain.models import ApplicationStatus

        application.status = ApplicationStatus.APPLIED
        application.submitted_at = datetime.now(timezone.utc)
    await db.flush()

    return AutoApplyResponse(
        application_id=result["application_id"],
        status=result["status"],
        log=result["log"],
        requires_captcha=result["requires_captcha"],
        requires_approval=result["requires_approval"],
    )


# ── Skill Gap & Interview ────────────────────────────────────

@router.get("/jobs/{job_id}/skill-gap", response_model=SkillGapResponse)
async def skill_gap(
    job_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = await JobRepository(db).get_by_id(job_id)
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    result = await SkillGapService().analyze(profile, job)
    await SkillGapRepository(db).save(user_id, job_id, result)
    return SkillGapResponse(job_id=job_id, **result)


@router.post("/applications/{application_id}/interview-prep", response_model=InterviewPrepResponse)
async def interview_prep(
    application_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    app_repo = ApplicationRepository(db)
    application = await app_repo.get_by_id(application_id)
    if not application or application.user_id != user_id:
        raise HTTPException(status_code=404, detail="Application not found")

    profile = await ProfileRepository(db).get_by_user_id(user_id)
    job = application.job
    if not profile or not job:
        raise HTTPException(status_code=404, detail="Profile or job not found")

    result = await InterviewPrepService().generate(profile, job)
    from app.domain.models import InterviewPrep

    prep = InterviewPrep(application_id=application.id, **result)
    db.add(prep)
    await db.flush()
    return prep


# ── Notifications ────────────────────────────────────────────

@router.get("/notifications", response_model=list[NotificationResponse])
async def list_notifications(
    unread_only: bool = False,
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    return await NotificationRepository(db).list_for_user(user_id, unread_only)


@router.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-job-agent-api"}
