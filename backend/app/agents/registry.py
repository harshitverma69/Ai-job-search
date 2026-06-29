from app.agents.ats_agent import ATSAgent
from app.agents.base import AgentOrchestrator, AgentRole
from app.agents.cover_letter_agent import CoverLetterAgent
from app.agents.job_search_agent import JobSearchAgent
from app.agents.memory_agent import MemoryAgent
from app.agents.reflection_agent import ReflectionAgent
from app.agents.resume_agent import ResumeAgent
from app.agents.support_agents import (
    CodeReviewAgent,
    DocumentationAgent,
    MonitoringAgent,
    SecurityAgent,
    TestingAgent,
)


def build_orchestrator() -> AgentOrchestrator:
    orchestrator = AgentOrchestrator()
    agents = [
        MemoryAgent(),
        ReflectionAgent(),
        ResumeAgent(),
        ATSAgent(),
        CoverLetterAgent(),
        JobSearchAgent(),
        TestingAgent(),
        DocumentationAgent(),
        SecurityAgent(),
        CodeReviewAgent(),
        MonitoringAgent(),
    ]
    for agent in agents:
        orchestrator.register(agent)
    return orchestrator


def get_agent_roles() -> list[str]:
    return [role.value for role in AgentRole if role != AgentRole.ORCHESTRATOR]
