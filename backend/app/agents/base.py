from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentRole(str, Enum):
    MEMORY = "memory_agent"
    REFLECTION = "reflection_agent"
    RESUME = "resume_agent"
    ATS = "ats_agent"
    COVER_LETTER = "cover_letter_agent"
    JOB_SEARCH = "job_search_agent"
    AUTO_APPLY = "auto_apply_agent"
    TESTING = "testing_agent"
    DOCUMENTATION = "documentation_agent"
    SECURITY = "security_agent"
    CODE_REVIEW = "code_review_agent"
    MONITORING = "monitoring_agent"
    ORCHESTRATOR = "orchestrator"


class AgentMessage(BaseModel):
    """Structured inter-agent communication."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender: AgentRole
    recipient: AgentRole
    task_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reply_to: str | None = None


class AgentResponse(BaseModel):
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
    agent: AgentRole


class BaseAgent(ABC):
    role: AgentRole

    def __init__(self, orchestrator: AgentOrchestrator | None = None) -> None:
        self.orchestrator = orchestrator

    @abstractmethod
    async def handle(self, message: AgentMessage) -> AgentResponse:
        pass

    async def send(
        self,
        recipient: AgentRole,
        task_type: str,
        payload: dict[str, Any],
        correlation_id: str | None = None,
    ) -> AgentResponse:
        if not self.orchestrator:
            raise RuntimeError(f"{self.role} has no orchestrator")
        message = AgentMessage(
            sender=self.role,
            recipient=recipient,
            task_type=task_type,
            payload=payload,
            correlation_id=correlation_id or str(uuid.uuid4()),
        )
        return await self.orchestrator.route(message)

    def log(self, action: str, **kwargs: Any) -> None:
        logger.info("agent_action", agent=self.role.value, action=action, **kwargs)


class AgentOrchestrator:
    """Routes messages between specialized agents."""

    def __init__(self) -> None:
        self._agents: dict[AgentRole, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        agent.orchestrator = self
        self._agents[agent.role] = agent

    async def route(self, message: AgentMessage) -> AgentResponse:
        agent = self._agents.get(message.recipient)
        if not agent:
            return AgentResponse(
                success=False,
                errors=[f"No agent registered for {message.recipient}"],
                agent=message.recipient,
            )
        logger.info(
            "agent_route",
            sender=message.sender.value,
            recipient=message.recipient.value,
            task=message.task_type,
        )
        return await agent.handle(message)

    async def execute_pipeline(self, steps: list[tuple[AgentRole, str, dict[str, Any]]]) -> list[AgentResponse]:
        correlation_id = str(uuid.uuid4())
        results: list[AgentResponse] = []
        context: dict[str, Any] = {}

        for recipient, task_type, payload in steps:
            merged = {**context, **payload}
            message = AgentMessage(
                sender=AgentRole.ORCHESTRATOR,
                recipient=recipient,
                task_type=task_type,
                payload=merged,
                correlation_id=correlation_id,
            )
            response = await self.route(message)
            results.append(response)
            if response.success:
                context.update(response.data)
            else:
                break
        return results

    def get_agent(self, role: AgentRole) -> BaseAgent | None:
        return self._agents.get(role)
