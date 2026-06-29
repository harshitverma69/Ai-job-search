"""Iterative ATS improvement loop — generate, score, improve until threshold."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from agents.ats_agent.engine.scorer import score_resume
from agents.resume_agent.engine.generator import generate_resume_markdown, validate_resume_structure
from agents.resume_agent.engine.improver import improve_resume_markdown
from agents.resume_agent.schemas import (
    ATSAnalysis,
    IterationResult,
    JobDescriptionData,
    ResumeContent,
    ResumeMode,
    UserProfileData,
)

MAX_ITERATIONS = 5


async def run_iteration_loop(
    profile: UserProfileData,
    job: JobDescriptionData,
    *,
    mode: ResumeMode = ResumeMode.ITERATE,
    target_score: float = 85.0,
    max_iterations: int = MAX_ITERATIONS,
    initial_markdown: str | None = None,
    on_iteration: Callable[[int, ATSAnalysis], Awaitable[None]] | None = None,
) -> IterationResult:
    version = 1
    resume_markdown = initial_markdown or generate_resume_markdown(profile, job, version=version)

    if mode == ResumeMode.GENERATE:
        analysis = score_resume(resume_markdown, job)
        return IterationResult(
            resume=ResumeContent(content_markdown=resume_markdown, version=version),
            ats_analysis=analysis,
            iterations=0,
        )

    iterations = 0
    analysis = score_resume(resume_markdown, job)
    if on_iteration:
        await on_iteration(iterations, analysis)

    while analysis.score < target_score and iterations < max_iterations:
        iterations += 1
        version += 1
        resume_markdown = improve_resume_markdown(resume_markdown, job, analysis)
        structure_errors = validate_resume_structure(resume_markdown)
        if structure_errors and mode != ResumeMode.OPTIMIZE:
            resume_markdown = generate_resume_markdown(profile, job, version=version)
        analysis = score_resume(resume_markdown, job)
        if on_iteration:
            await on_iteration(iterations, analysis)

    return IterationResult(
        resume=ResumeContent(content_markdown=resume_markdown, version=version),
        ats_analysis=analysis,
        iterations=iterations,
    )
