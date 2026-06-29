"""Job Search Agent input/output contracts."""

from pydantic import BaseModel, Field


class JobSearchInputContract(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    location: str = ""
    experience_level: str = ""
    remote: bool = False
    salary_min: float | None = None
    preferred_companies: list[str] = Field(default_factory=list)
    sources: list[str] = Field(
        default_factory=lambda: ["linkedin", "indeed", "wellfound", "naukri"]
    )
    limit: int = Field(default=50, ge=1, le=200)


class JobSearchOutputContract(BaseModel):
    jobs: list[dict] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    count: int = 0


class ResumeGenerateInputContract(BaseModel):
    user_id: str
    job_id: str


class ResumeGenerateOutputContract(BaseModel):
    resume_version_id: str
    disk_path: str
    ats_score: float


class ATSScoreInputContract(BaseModel):
    resume_version_id: str
    job_id: str


class ATSScoreOutputContract(BaseModel):
    score: float
    missing_keywords: list[str] = Field(default_factory=list)
    passed: bool = False


class CoverLetterInputContract(BaseModel):
    user_id: str
    job_id: str
    tone: str = "professional"


class CoverLetterOutputContract(BaseModel):
    cover_letter_id: str
    selected_version: int
    total_score: float


class ApplySubmitInputContract(BaseModel):
    application_id: str
    approve: bool = False


class ApplySubmitOutputContract(BaseModel):
    status: str
    requires_approval: bool = True
    requires_captcha: bool = False


class MemoryRecallInputContract(BaseModel):
    user_id: str
    query: str


class MemoryRecallOutputContract(BaseModel):
    entries: list[dict] = Field(default_factory=list)
    top_k: int = 0


class ReflectionInputContract(BaseModel):
    user_id: str
    task_type: str
    resource_id: str


class ReflectionOutputContract(BaseModel):
    report_id: str
    findings: list[str] = Field(default_factory=list)
