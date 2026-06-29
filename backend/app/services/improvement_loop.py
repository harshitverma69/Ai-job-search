import json
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tracking import LangfuseTracker
from app.core.config import get_settings
from app.core.logging import get_logger
from app.domain.models import Job, MemoryType, UserProfile
from app.repositories.memory_repository import MemoryRepository
from app.services import ATSService, ResumeService
from app.services.evaluation_pipeline import EvaluationPipeline
from app.services.memory_service import MemoryService

logger = get_logger(__name__)


REFLECTION_QUESTIONS = [
    "Was this resume better than the previous one?",
    "Which ATS keywords were missing?",
    "Which projects were not highlighted?",
    "Which skills should be promoted?",
    "Could the summary be improved?",
    "Is the resume too long?",
    "Is the cover letter repetitive?",
    "Can the wording become more impactful?",
]


class ReflectionEngine:
    """Post-task self-reflection — persisted to disk/MongoDB, not RAM."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = MemoryRepository(session)
        self.memory = MemoryService(session)
        self.evaluator = EvaluationPipeline()

    async def reflect(
        self,
        user_id: UUID,
        task_type: str,
        before: dict[str, Any],
        after: dict[str, Any],
        job: Job | None = None,
        score_before: float | None = None,
        score_after: float | None = None,
    ) -> dict[str, Any]:
        findings: list[str] = []
        improvements: list[str] = []

        if score_before is not None and score_after is not None:
            delta = score_after - score_before
            if delta > 0:
                findings.append(f"Score improved by {delta:.1f} points ({score_before} → {score_after})")
            elif delta == 0:
                findings.append("No score improvement in this iteration")
            else:
                findings.append(f"Score decreased by {abs(delta):.1f} points — review changes")

        eval_after = self.evaluator.evaluate_resume(after, job.required_skills if job else None)
        for issue in eval_after.get("issues", []):
            findings.append(issue)
            improvements.append(f"Address: {issue}")

        questions_answered = {}
        for q in REFLECTION_QUESTIONS:
            questions_answered[q] = _answer_question(q, before, after, job)

        report_data = {
            "task_type": task_type,
            "resource_id": str(job.id) if job else None,
            "job_id": str(job.id) if job else None,
            "questions": questions_answered,
            "findings": findings,
            "improvements": improvements,
            "score_before": score_before,
            "score_after": score_after,
        }

        persisted = await self.memory.persist_reflection(
            user_id=user_id,
            report_data=report_data,
            job_id=job.id if job else None,
            company=job.company if job else None,
        )

        return {
            "report_id": persisted["report_id"],
            "findings": findings,
            "improvements": improvements,
            "questions": questions_answered,
            "score_before": score_before,
            "score_after": score_after,
            "disk_path": persisted.get("disk_path"),
        }


def _answer_question(question: str, before: dict, after: dict, job: Job | None) -> str:
    if "better than the previous" in question:
        return "Yes" if after.get("ats_score", 0) >= before.get("ats_score", 0) else "No — needs more work"
    if "keywords were missing" in question and job:
        text = json.dumps(after).lower()
        missing = [s for s in (job.required_skills or []) if s.lower() not in text]
        return ", ".join(missing[:5]) if missing else "None — good coverage"
    if "summary be improved" in question:
        return "Consider stronger opening line and measurable achievements"
    if "too long" in question:
        wc = len(json.dumps(after).split())
        return f"Word count ~{wc} — {'acceptable' if wc < 1200 else 'consider trimming'}"
    return "Review recommended"


class ImprovementLoop:
    """
    Self-improvement loop with disk persistence.
    Only current resume kept in RAM — every version archived immediately.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.settings = get_settings()
        self.session = session
        self.memory = MemoryService(session)
        self.repo = MemoryRepository(session)
        self.resume_service = ResumeService()
        self.ats_service = ATSService()
        self.evaluator = EvaluationPipeline()
        self.reflection = ReflectionEngine(session)

    async def generate_improved_resume(
        self,
        user_id: UUID,
        profile: UserProfile,
        job: Job,
    ) -> dict[str, Any]:
        prior = await self.memory.recall(
            user_id=user_id,
            query=f"{job.title} {job.company} resume",
            memory_types=[MemoryType.RESUME_VERSION, MemoryType.RESUME_GENERATED, MemoryType.ATS_SCORE],
            company=job.company,
            job_id=job.id,
        )

        best_prior = await self.memory.get_best_resume_for_job(user_id, job.id)
        version_meta: list[dict] = []

        if best_prior:
            current_content = dict(best_prior["content"])
            current_score = best_prior["ats_score"] or 0.0
            version_num = best_prior["version_number"]
        else:
            current_content = await self.resume_service.generate_tailored_resume(profile, job)
            master = profile.master_resume or {}
            current_content = {**master, **current_content}
            ats_result = await self.ats_service.analyze(current_content, job)
            current_score = ats_result["ats_score"]
            version_num = 0
            persisted = await self.memory.persist_resume_version(
                user_id=user_id,
                job_id=job.id,
                version_number=1,
                content=current_content,
                ats_score=current_score,
                changelog=["Initial generation"],
                is_final=False,
            )
            version_meta.append({
                "version": 1,
                "ats_score": current_score,
                "disk_path": persisted["disk_path"],
            })
            version_num = 1
            current_content = dict(current_content)
            del persisted

        iterations = 0
        target = self.settings.ats_target_score
        previous_score = current_score
        plateau_count = 0

        while iterations < self.settings.max_improvement_iterations and current_score < target:
            iterations += 1
            ats_result = await self.ats_service.analyze(current_content, job)
            missing_keywords = ats_result.get("missing_keywords", [])

            if not missing_keywords:
                plateau_count += 1
                if plateau_count >= 2:
                    break
            else:
                plateau_count = 0

            improved, changes = self._rewrite_without_fabrication(
                current_content, profile, missing_keywords, ats_result.get("suggestions", [])
            )
            if not changes:
                break

            new_ats = await self.ats_service.analyze(improved, job)
            new_score = new_ats["ats_score"]
            version_num += 1
            delta = new_score - previous_score

            persisted = await self.memory.persist_resume_version(
                user_id=user_id,
                job_id=job.id,
                version_number=version_num,
                content=improved,
                ats_score=new_score,
                changelog=changes,
                improvement_delta=delta,
                is_final=new_score >= target,
            )
            version_meta.append({
                "version": version_num,
                "ats_score": new_score,
                "delta": delta,
                "disk_path": persisted["disk_path"],
            })

            await self.reflection.reflect(
                user_id=user_id,
                task_type="resume_improvement",
                before={**current_content, "ats_score": previous_score},
                after={**improved, "ats_score": new_score},
                job=job,
                score_before=previous_score,
                score_after=new_score,
            )

            if new_score <= previous_score + 0.5:
                plateau_count += 1
                if plateau_count >= 2:
                    break

            current_content = improved
            previous_score = new_score
            current_score = new_score

        quality = self.evaluator.evaluate_resume(current_content, job.required_skills)
        await self.repo.save_quality_evaluation(user_id, {
            "output_type": "resume",
            "resource_id": str(job.id),
            "checks": quality["checks"],
            "passed": quality["passed"],
            "overall_score": quality["overall_score"],
            "issues": quality["issues"],
        })

        if version_meta:
            await self.memory.persist_resume_version(
                user_id=user_id,
                job_id=job.id,
                version_number=version_num,
                content=current_content,
                ats_score=current_score,
                changelog=[m.get("disk_path", "") for m in version_meta],
                is_final=True,
            )

        final_resume = dict(current_content)
        self.memory.evict_context()

        return {
            "final_resume": final_resume,
            "final_ats_score": current_score,
            "target_score": target,
            "target_reached": current_score >= target,
            "iterations": iterations,
            "versions": version_meta,
            "quality_evaluation": quality,
            "prior_memories_used": prior["has_prior_work"],
            "context_top_k": prior.get("top_k_loaded", 0),
            "storage": "disk+mongodb+qdrant",
        }

    def _rewrite_without_fabrication(
        self,
        resume: dict,
        profile: UserProfile,
        missing_keywords: list[str],
        suggestions: list[str],
    ) -> tuple[dict, list[str]]:
        improved = dict(resume)
        changes: list[str] = []
        profile_skills = {s.lower(): s for s in (profile.skills or [])}
        existing_skills = [str(s) for s in improved.get("skills", [])]
        existing_lower = {s.lower() for s in existing_skills}

        for keyword in missing_keywords:
            kw_lower = keyword.lower()
            if kw_lower in profile_skills and kw_lower not in existing_lower:
                existing_skills.insert(0, profile_skills[kw_lower])
                changes.append(f"Promoted existing skill: {profile_skills[kw_lower]}")
                existing_lower.add(kw_lower)
            elif kw_lower in existing_lower:
                skill = next(s for s in existing_skills if s.lower() == kw_lower)
                existing_skills.remove(skill)
                existing_skills.insert(0, skill)
                changes.append(f"Reordered skill: {skill}")

        if changes:
            improved["skills"] = existing_skills

        summary = improved.get("summary", "")
        for old, new in {
            "was responsible for": "led",
            "worked on": "built",
            "helped with": "contributed to",
        }.items():
            if old in summary.lower():
                summary = summary.replace(old, new)
                changes.append(f"Improved action verbs: '{old}' → '{new}'")
        if summary != improved.get("summary"):
            improved["summary"] = summary

        for suggestion in suggestions[:2]:
            if "action verb" in suggestion.lower():
                improved["action_verbs_used"] = ["led", "built", "optimized", "delivered"]
                changes.append("Added strong action verbs")
                break

        return improved, changes
