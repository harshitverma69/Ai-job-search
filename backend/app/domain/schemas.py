from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.models import ApplicationStatus, EmploymentType, JobSource, WorkMode


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ── Profile ──────────────────────────────────────────────────

class UserProfileCreate(BaseModel):
    desired_titles: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    years_experience: int = 0
    preferred_locations: list[str] = Field(default_factory=list)
    work_mode: WorkMode = WorkMode.REMOTE
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str = "USD"
    preferred_companies: list[str] = Field(default_factory=list)
    company_size: str | None = None
    industry: str | None = None
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    notice_period_days: int | None = None
    visa_status: str | None = None
    master_resume: dict[str, Any] = Field(default_factory=dict)
    portfolio_links: list[str] = Field(default_factory=list)
    github_url: str | None = None
    linkedin_url: str | None = None
    website_url: str | None = None
    projects: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class UserProfileResponse(UserProfileCreate, ORMModel):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime


# ── Jobs ─────────────────────────────────────────────────────

class NormalizedJob(BaseModel):
    external_id: str
    source: JobSource
    title: str
    company: str
    location: str | None = None
    work_mode: WorkMode | None = None
    employment_type: EmploymentType | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = "USD"
    description: str
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    seniority: str | None = None
    apply_url: str
    posted_at: datetime | None = None
    raw_data: dict[str, Any] = Field(default_factory=dict)


class JobResponse(NormalizedJob, ORMModel):
    id: UUID
    created_at: datetime


class JobSearchRequest(BaseModel):
    titles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    sources: list[JobSource] = Field(default_factory=list)
    limit: int = Field(default=50, ge=1, le=200)


# ── Matching ─────────────────────────────────────────────────

class MatchBreakdown(BaseModel):
    skill_overlap: float
    experience_fit: float
    location_preference: float
    salary_fit: float
    employment_type: float
    seniority: float
    required_technologies: float
    nice_to_have: float


class JobMatchResponse(BaseModel):
    job_id: UUID
    overall_score: float
    breakdown: MatchBreakdown
    explanation: str


# ── Resume & ATS ─────────────────────────────────────────────

class ResumeGenerateRequest(BaseModel):
    job_id: UUID
    format: str = Field(default="pdf", pattern="^(pdf|docx|both)$")


class ATSAnalysisResponse(BaseModel):
    ats_score: float
    missing_keywords: list[str]
    formatting_issues: list[str]
    readability_score: float
    suggestions: list[str]
    optimized_summary: str | None = None


class CoverLetterRequest(BaseModel):
    job_id: UUID
    tone: str = "professional"


class CoverLetterResponse(BaseModel):
    content: str
    highlights: list[str]


# ── Outreach ─────────────────────────────────────────────────

class OutreachRequest(BaseModel):
    application_id: UUID
    message_types: list[str] = Field(
        default_factory=lambda: ["cold_email", "linkedin_connect", "follow_up", "thank_you"]
    )


class OutreachMessageResponse(ORMModel):
    id: UUID
    message_type: str
    subject: str | None
    body: str
    created_at: datetime


# ── Applications ─────────────────────────────────────────────

class ApplicationCreate(BaseModel):
    job_id: UUID
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str | None = None
    reminder_at: datetime | None = None


class ApplicationUpdate(BaseModel):
    status: ApplicationStatus | None = None
    notes: str | None = None
    reminder_at: datetime | None = None


class ApplicationResponse(ORMModel):
    id: UUID
    user_id: UUID
    job_id: UUID
    status: ApplicationStatus
    notes: str | None
    reminder_at: datetime | None
    resume_url: str | None
    cover_letter_url: str | None
    ats_score: float | None
    requires_approval: bool
    approved_at: datetime | None
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    job: JobResponse | None = None


class ApplicationAnalytics(BaseModel):
    total: int
    by_status: dict[str, int]
    avg_match_score: float
    applications_this_week: int


# ── Auto Apply ───────────────────────────────────────────────

class AutoApplyRequest(BaseModel):
    application_id: UUID
    approve: bool = False


class AutoApplyLogEntry(BaseModel):
    action: str
    timestamp: datetime
    success: bool
    details: str | None = None


class AutoApplyResponse(BaseModel):
    application_id: UUID
    status: str
    log: list[AutoApplyLogEntry]
    requires_captcha: bool = False
    requires_approval: bool = False


# ── Skill Gap & Interview ────────────────────────────────────

class SkillGapResponse(BaseModel):
    job_id: UUID
    missing_skills: list[str]
    learning_roadmap: list[dict[str, Any]]
    suggested_certifications: list[str]
    priority_ranking: list[dict[str, Any]]


class InterviewPrepResponse(ORMModel):
    id: UUID
    application_id: UUID
    company_research: str
    technical_questions: list[str]
    behavioral_questions: list[str]
    star_responses: list[dict[str, Any]]
    coding_topics: list[str]
    checklist: list[str]
    created_at: datetime


# ── Notifications ────────────────────────────────────────────

class NotificationResponse(ORMModel):
    id: UUID
    title: str
    body: str
    notification_type: str
    is_read: bool
    extra_data: dict[str, Any]
    created_at: datetime


# ── Auth ─────────────────────────────────────────────────────

class UserCreate(BaseModel):
    clerk_id: str
    email: EmailStr
    full_name: str | None = None


class UserResponse(ORMModel):
    id: UUID
    clerk_id: str
    email: EmailStr
    full_name: str | None
    created_at: datetime
