"""Central bridge: service layer → agent execution with retry and event capture."""

from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from agents import get_agent_registry
from core.base_agent import AgentContext
from core.events import DomainEvent, EventType, get_event_bus
from core.logger import get_logger
from core.orchestration.agent_input import build_agent_input
from core.schemas import (
    ApplyInput,
    ATSOptimizerInput,
    CoverLetterInput,
    InterviewPrepInput,
    JobSearchInput,
    MatchingInput,
    MemoryInput,
    ReflectionInput,
    ResumeBuilderInput,
    SelfImprovementInput,
)

logger = get_logger(__name__)

AGENT_INPUT_TYPES: dict[str, type[BaseModel]] = {
    "job_search": JobSearchInput,
    "matching": MatchingInput,
    "resume": ResumeBuilderInput,
    "ats": ATSOptimizerInput,
    "cover_letter": CoverLetterInput,
    "apply": ApplyInput,
    "memory": MemoryInput,
    "reflection": ReflectionInput,
    "self_improvement": SelfImprovementInput,
    "interview_prep": InterviewPrepInput,
}


class AgentExecutionResult(BaseModel):
    """Standard agent response envelope for API and service layers."""

    agent: str
    status: Literal["success", "failed"]
    output: dict[str, Any] = Field(default_factory=dict)
    events: list[str] = Field(default_factory=list)
    error: str | None = None
    execution_log: dict[str, Any] | None = None


class AgentRunner:
    """
    Runs agents from the service layer with:
    - structured input building
    - one retry on transient failure
    - event capture
    - failure logging (no silent ignores)
    """

    def __init__(self, *, max_retries: int = 1) -> None:
        self._max_retries = max_retries
        self._registry = get_agent_registry()

    async def run(
        self,
        agent_name: str,
        payload: dict[str, Any],
        *,
        user_id: str,
        correlation_id: str | None = None,
    ) -> AgentExecutionResult:
        if agent_name not in self._registry:
            return AgentExecutionResult(
                agent=agent_name,
                status="failed",
                error=f"Unknown agent: {agent_name}",
            )

        bus = get_event_bus()
        events_before = len(bus.get_event_log())
        last_error: str | None = None

        for attempt in range(self._max_retries + 1):
            try:
                input_data = build_agent_input(agent_name, payload, user_id=user_id)
                agent_cls = self._registry[agent_name]
                agent = agent_cls()
                ctx = AgentContext(
                    user_id=user_id,
                    correlation_id=correlation_id or str(uuid4()),
                )
                output = await agent.run(input_data, ctx)
                new_events = bus.get_event_log()[events_before:]
                event_names = [e.event_type.value for e in new_events]
                return AgentExecutionResult(
                    agent=agent_name,
                    status="success",
                    output=output.model_dump(),
                    events=event_names,
                    execution_log=(
                        agent.last_execution_log.model_dump()
                        if agent.last_execution_log
                        else None
                    ),
                )
            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    "agent_run_failed",
                    agent=agent_name,
                    attempt=attempt + 1,
                    error=last_error,
                )
                if attempt >= self._max_retries:
                    break

        new_events = bus.get_event_log()[events_before:]
        event_names = [e.event_type.value for e in new_events]
        if EventType.FAILURE.value not in event_names:
            await bus.publish(
                DomainEvent(
                    event_type=EventType.FAILURE,
                    aggregate_id=user_id,
                    aggregate_type="agent",
                    payload={
                        "agent": agent_name,
                        "error": last_error,
                        "user_id": user_id,
                    },
                    correlation_id=correlation_id,
                )
            )
            event_names.append(EventType.FAILURE.value)

        return AgentExecutionResult(
            agent=agent_name,
            status="failed",
            output={},
            events=event_names,
            error=last_error,
        )


_runner: AgentRunner | None = None


def get_agent_runner() -> AgentRunner:
    global _runner
    if _runner is None:
        _runner = AgentRunner()
    return _runner
