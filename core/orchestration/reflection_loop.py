"""Self-improvement loop: Resume → ATS → Reflection with bounded retries."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from agents.ats_agent import ATSAgent
from agents.reflection_agent import ReflectionAgent
from agents.resume_agent import ResumeAgent
from core.base_agent import AgentContext
from core.config import get_settings
from core.logger import get_logger
from core.schemas import (
    ATSOptimizerInput,
    ReflectionInput,
    ResumeBuilderInput,
)

logger = get_logger(__name__)


class ReflectionLoopResult(BaseModel):
    iterations: int
    final_ats_score: float
    target_reached: bool
    resume_version_id: str = ""
    feedback_history: list[dict[str, Any]] = Field(default_factory=list)


class ReflectionLoop:
    """
    After every resume generation:
    1. ResumeAgent generates resume
    2. ATSAgent scores it
    3. ReflectionAgent analyzes score
    4. If score < threshold, ResumeAgent re-runs with feedback
    5. Repeat until target score or max iterations
    """

    def __init__(
        self,
        resume_agent: ResumeAgent | None = None,
        ats_agent: ATSAgent | None = None,
        reflection_agent: ReflectionAgent | None = None,
    ) -> None:
        self._resume_agent = resume_agent or ResumeAgent()
        self._ats_agent = ats_agent or ATSAgent()
        self._reflection_agent = reflection_agent or ReflectionAgent()
        self._settings = get_settings()

    async def run(
        self,
        *,
        user_id: str,
        job_id: str,
        context: AgentContext | None = None,
        feedback: list[str] | None = None,
    ) -> ReflectionLoopResult:
        ctx = context or AgentContext(user_id=user_id)
        feedback_history: list[dict[str, Any]] = []
        current_feedback = feedback or []
        resume_version_id = ""
        final_score = 0.0
        max_iterations = self._settings.max_improvement_iterations
        target_score = self._settings.ats_target_score

        for iteration in range(1, max_iterations + 1):
            logger.info(
                "reflection_loop_iteration",
                iteration=iteration,
                max_iterations=max_iterations,
                trace_id=ctx.trace_id,
            )

            resume_input = ResumeBuilderInput(user_id=user_id, job_id=job_id)
            if current_feedback:
                ctx.metadata["improvement_feedback"] = current_feedback

            resume_output = await self._resume_agent.run(resume_input, ctx)
            resume_version_id = resume_output.resume_version_id or f"resume-{job_id}-{iteration}"

            ats_output = await self._ats_agent.run(
                ATSOptimizerInput(resume_version_id=resume_version_id, job_id=job_id),
                ctx,
            )
            final_score = ats_output.score if ats_output.score > 0 else resume_output.ats_score

            reflection_output = await self._reflection_agent.run(
                ReflectionInput(
                    user_id=user_id,
                    task_type="resume_ats_improvement",
                    resource_id=resume_version_id,
                ),
                ctx,
            )

            iteration_record = {
                "iteration": iteration,
                "ats_score": final_score,
                "findings": reflection_output.findings,
                "missing_keywords": ats_output.missing_keywords,
            }
            feedback_history.append(iteration_record)

            if final_score >= target_score:
                logger.info(
                    "reflection_loop_target_reached",
                    score=final_score,
                    iteration=iteration,
                )
                return ReflectionLoopResult(
                    iterations=iteration,
                    final_ats_score=final_score,
                    target_reached=True,
                    resume_version_id=resume_version_id,
                    feedback_history=feedback_history,
                )

            current_feedback = reflection_output.findings or ats_output.missing_keywords

        logger.warning(
            "reflection_loop_max_iterations",
            final_score=final_score,
            max_iterations=max_iterations,
        )
        return ReflectionLoopResult(
            iterations=max_iterations,
            final_ats_score=final_score,
            target_reached=False,
            resume_version_id=resume_version_id,
            feedback_history=feedback_history,
        )
