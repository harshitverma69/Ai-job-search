from pydantic import BaseModel, Field, computed_field, model_validator


class JobRecord(BaseModel):
    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    salary: str = ""
    job_type: str = ""
    apply_url: str = ""
    source: str = ""
    posted_at: str = ""
    embedding_ready: bool = False


class JobSearchMetadata(BaseModel):
    total_found: int = 0
    deduplicated: int = 0
    filtered: int = 0


class JobSearchInput(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    location: str = ""
    experience_level: str = ""
    remote: bool = False
    salary_min: float | None = None
    preferred_companies: list[str] = Field(default_factory=list)
    sources: list[str] = Field(
        default_factory=lambda: ["linkedin", "indeed", "wellfound", "naukri"]
    )
    strict_location: bool = False
    limit: int = Field(default=50, ge=1, le=200)
    use_mock_connectors: bool = False

    @model_validator(mode="before")
    @classmethod
    def migrate_legacy_fields(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        payload = dict(data)
        if not payload.get("keywords") and payload.get("titles"):
            payload["keywords"] = payload.pop("titles")
        if not payload.get("location") and payload.get("locations"):
            locations = payload.pop("locations")
            if isinstance(locations, list) and locations:
                payload["location"] = locations[0]
        return payload


class JobSearchOutput(BaseModel):
    jobs: list[JobRecord] = Field(default_factory=list)
    metadata: JobSearchMetadata = Field(default_factory=JobSearchMetadata)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def count(self) -> int:
        return len(self.jobs)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def job_ids(self) -> list[str]:
        return [f"{job.source}:{job.company}:{job.title}" for job in self.jobs]


class MatchingInput(BaseModel):
    user_id: str
    job_ids: list[str] = Field(default_factory=list)
    user_profile: UserProfileInput | None = None
    jobs: list[JobDescriptionInput] = Field(default_factory=list)


class MatchDetailOutput(BaseModel):
    job_id: str
    score: float = 0.0
    explanation: str = ""
    breakdown: dict = Field(default_factory=dict)


class MatchingOutput(BaseModel):
    matches: list[dict] = Field(default_factory=list)
    count: int = 0
    ranked_job_ids: list[str] = Field(default_factory=list)
    top_job_id: str = ""
    scores: dict[str, float] = Field(default_factory=dict)
    top_score: float = 0.0


class UserProfileInput(BaseModel):
    full_name: str = ""
    email: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: str | list[dict] = ""
    projects: list[str | dict] = Field(default_factory=list)
    education: str = ""
    certifications: list[str] = Field(default_factory=list)
    summary: str = ""


class JobDescriptionInput(BaseModel):
    title: str = ""
    company: str = ""
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)


class ATSBreakdownOutput(BaseModel):
    keywords: float = 0.0
    skills: float = 0.0
    experience: float = 0.0
    formatting: float = 0.0
    readability: float = 0.0


class ATSAnalysisOutput(BaseModel):
    score: float = 0.0
    breakdown: ATSBreakdownOutput = Field(default_factory=ATSBreakdownOutput)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class ResumeArtifactOutput(BaseModel):
    content_markdown: str = ""
    pdf_url: str = ""
    docx_url: str = ""
    version: int = 0


class ResumeBuilderInput(BaseModel):
    user_id: str
    job_id: str
    user_profile: UserProfileInput | None = None
    job_description: JobDescriptionInput | None = None
    mode: str = "ITERATE"
    target_ats_score: float = Field(default=85.0, ge=0.0, le=100.0)


class ResumeBuilderOutput(BaseModel):
    resume_version_id: str
    disk_path: str = ""
    ats_score: float = 0.0
    resume: ResumeArtifactOutput = Field(default_factory=ResumeArtifactOutput)
    ats_analysis: ATSAnalysisOutput = Field(default_factory=ATSAnalysisOutput)
    iterations: int = 0


class ATSOptimizerInput(BaseModel):
    resume_version_id: str
    job_id: str
    resume_markdown: str = ""
    job_description: JobDescriptionInput | None = None


class ATSOptimizerOutput(BaseModel):
    score: float
    missing_keywords: list[str] = Field(default_factory=list)
    passed: bool = False
    suggestions: list[str] = Field(default_factory=list)
    breakdown: ATSBreakdownOutput = Field(default_factory=ATSBreakdownOutput)
    matched_keywords: list[str] = Field(default_factory=list)


class CoverLetterInput(BaseModel):
    user_id: str
    job_id: str
    tone: str = "professional"
    user_profile: UserProfileInput | None = None
    job_description: JobDescriptionInput | None = None
    num_versions: int = Field(default=3, ge=1, le=5)


class CoverLetterOutput(BaseModel):
    cover_letter_id: str
    selected_version: int
    total_score: float
    content: str = ""
    all_versions: list[dict] = Field(default_factory=list)


class ApplyInput(BaseModel):
    application_id: str
    approve: bool = False
    apply_url: str = ""
    job_id: str = ""
    resume_path: str | None = None
    cover_letter: str | None = None
    profile: dict = Field(default_factory=dict)

    model_config = {"extra": "allow"}


class ApplyOutput(BaseModel):
    status: str
    requires_approval: bool = True
    requires_captcha: bool = False


class MemoryInput(BaseModel):
    user_id: str
    query: str


class MemoryOutput(BaseModel):
    entries: list[dict] = Field(default_factory=list)
    top_k: int = 0


class ReflectionInput(BaseModel):
    user_id: str
    task_type: str
    resource_id: str


class ReflectionOutput(BaseModel):
    report_id: str
    findings: list[str] = Field(default_factory=list)


class InterviewPrepInput(BaseModel):
    application_id: str


class InterviewPrepOutput(BaseModel):
    prep_id: str
    checklist: list[str] = Field(default_factory=list)


class InteractionLogInput(BaseModel):
    user_request: str = ""
    agent_response: str = ""
    execution_result: str = ""
    agent_name: str = ""
    metadata: dict = Field(default_factory=dict)


class WorkflowResultInput(BaseModel):
    workflow: str = ""
    result: str = ""
    issues: list[str] = Field(default_factory=list)
    output: dict = Field(default_factory=dict)


class UserFeedbackInput(BaseModel):
    message: str = ""
    sentiment: str = ""
    category: str = ""


class FailureReportInput(BaseModel):
    component: str = ""
    reason: str = ""
    impact: str = ""
    fix_suggestion: str = ""


class SelfImprovementInput(BaseModel):
    """Observation payload for the brain layer — does not execute downstream tasks."""

    user_id: str
    interaction_log: InteractionLogInput | None = None
    workflow_result: WorkflowResultInput | None = None
    user_feedback: UserFeedbackInput | None = None
    failure_report: FailureReportInput | None = None


class MemoryUpdateOutput(BaseModel):
    status: str = "memory_updated"
    new_memories: list[dict] = Field(default_factory=list)
    updated_memories: list[dict] = Field(default_factory=list)


class ReflectionResultOutput(BaseModel):
    status: str = "reflected"
    summary: str = ""
    insights: list[str] = Field(default_factory=list)


class ImprovementPlanOutput(BaseModel):
    status: str = "improvement_plan"
    agents: dict[str, list[str]] = Field(default_factory=dict)


class SelfImprovementOutput(BaseModel):
    memory_update: MemoryUpdateOutput = Field(default_factory=MemoryUpdateOutput)
    reflection: ReflectionResultOutput = Field(default_factory=ReflectionResultOutput)
    improvement_plan: ImprovementPlanOutput = Field(default_factory=ImprovementPlanOutput)
