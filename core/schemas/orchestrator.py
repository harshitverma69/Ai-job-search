"""Schemas for the master orchestrator pipeline."""

from enum import Enum

from pydantic import BaseModel, Field


class IntentType(str, Enum):
    COVER_LETTER_TASK = "COVER_LETTER_TASK"
    JOB_APPLICATION_AUTOMATION = "JOB_APPLICATION_AUTOMATION"
    WEB_SCRAPING = "WEB_SCRAPING"
    WORKFLOW_TRIGGER = "WORKFLOW_TRIGGER"
    MIXED_PIPELINE = "MIXED_PIPELINE"


class AgentName(str, Enum):
    BROWSER_AUTOMATION = "BrowserAutomationAgent"
    COVER_LETTER = "CoverLetterAgent"
    N8N = "n8n"
    MEMORY = "MemoryAgent"
    SELF_IMPROVEMENT = "SelfImprovementAgent"


class AgentTask(BaseModel):
    agent: AgentName
    action: str


class TaskDecomposition(BaseModel):
    intent: IntentType
    tasks: list[AgentTask] = Field(default_factory=list)


class CrossAgentMessage(BaseModel):
    from_agent: str = Field(alias="from")
    to_agent: str = Field(alias="to")
    data: dict = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


class AgentHealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"


class SystemHealthMonitor(BaseModel):
    browser_agent: AgentHealthStatus = AgentHealthStatus.HEALTHY
    cover_letter_agent: AgentHealthStatus = AgentHealthStatus.HEALTHY
    n8n: AgentHealthStatus = AgentHealthStatus.HEALTHY
    memory_agent: AgentHealthStatus = AgentHealthStatus.HEALTHY

    @property
    def overall(self) -> str:
        statuses = [
            self.browser_agent,
            self.cover_letter_agent,
            self.n8n,
            self.memory_agent,
        ]
        if any(s == AgentHealthStatus.FAILED for s in statuses):
            return "red"
        if any(s == AgentHealthStatus.DEGRADED for s in statuses):
            return "yellow"
        return "green"


class MasterOrchestratorInput(BaseModel):
    user_id: str
    request: str
    keywords: list[str] = Field(default_factory=list)
    location: str = ""
    job_id: str = ""
    profile: dict = Field(default_factory=dict)
    job: dict = Field(default_factory=dict)
    trigger_n8n: bool = True
    n8n_workflow: str = "scheduled-job-search"
    use_mock_connectors: bool = True


class MasterOrchestratorOutput(BaseModel):
    status: str
    intent: IntentType
    results: dict = Field(default_factory=dict)
    workflows_triggered: list[str] = Field(default_factory=list)
    generated_documents: list[str] = Field(default_factory=list)
    memory_updates: list[str] = Field(default_factory=list)
    system_health: str = "green"
    task_plan: TaskDecomposition | None = None
    cross_agent_messages: list[CrossAgentMessage] = Field(default_factory=list)
    improvement_insights: list[str] = Field(default_factory=list)


class TestScenario(BaseModel):
    test_suite: str
    scenario: str
    steps: list[str] = Field(default_factory=list)
    expected_output: str = "success"


class CoverageReport(BaseModel):
    unit_tests: str
    integration_tests: str


class QAValidationOutput(BaseModel):
    test_status: str
    coverage: CoverageReport
    issues_found: list[str] = Field(default_factory=list)
    risk_level: str = "low"
    recommendations: list[str] = Field(default_factory=list)
    scenarios: list[TestScenario] = Field(default_factory=list)
