"""Post-task observer — routes outcomes to the self-improvement brain layer."""

from __future__ import annotations

from typing import Any

from core.base_agent import AgentContext
from core.schemas import (
    FailureReportInput,
    InteractionLogInput,
    SelfImprovementInput,
    SelfImprovementOutput,
    UserFeedbackInput,
    WorkflowResultInput,
)
from agents.self_improvement_agent import SelfImprovementAgent


async def observe_and_learn(
    *,
    user_id: str,
    interaction_log: dict[str, Any] | None = None,
    workflow_result: dict[str, Any] | None = None,
    user_feedback: dict[str, Any] | None = None,
    failure_report: dict[str, Any] | None = None,
    agent: SelfImprovementAgent | None = None,
    context: AgentContext | None = None,
) -> SelfImprovementOutput:
    """Invoke the brain layer after any agent or workflow completes."""
    brain = agent or SelfImprovementAgent()
    ctx = context or AgentContext(user_id=user_id)

    payload = SelfImprovementInput(
        user_id=user_id,
        interaction_log=InteractionLogInput(**interaction_log) if interaction_log else None,
        workflow_result=WorkflowResultInput(**workflow_result) if workflow_result else None,
        user_feedback=UserFeedbackInput(**user_feedback) if user_feedback else None,
        failure_report=FailureReportInput(**failure_report) if failure_report else None,
    )
    return await brain.run(payload, ctx)
