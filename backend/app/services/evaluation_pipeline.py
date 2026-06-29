import hashlib
import re
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EvaluationPipeline:
    """
    Quality gates for every AI output.
    Resume and cover letter checks before delivery.
    """

    ACTION_VERBS = {
        "achieved", "built", "delivered", "designed", "developed", "implemented",
        "improved", "led", "optimized", "reduced", "scaled", "shipped", "architected",
    }

    PASSIVE_INDICATORS = {"was responsible", "was involved", "helped with", "assisted in"}

    def evaluate_resume(self, resume: dict[str, Any], job_keywords: list[str] | None = None) -> dict[str, Any]:
        text = str(resume).lower()
        checks: dict[str, Any] = {}
        issues: list[str] = []

        # Grammar / completeness (heuristic)
        checks["section_completeness"] = all(resume.get(s) for s in ["summary", "skills", "experience"])
        if not checks["section_completeness"]:
            issues.append("Missing required resume sections")

        # Formatting
        checks["formatting"] = not any(c in text for c in ["<table", "│", "┌"])
        if not checks["formatting"]:
            issues.append("Avoid tables/columns for ATS compatibility")

        # Keyword coverage
        keywords = [k.lower() for k in (job_keywords or [])]
        if keywords:
            matched = sum(1 for k in keywords if k in text)
            checks["keyword_coverage"] = round(matched / len(keywords) * 100, 1)
            if checks["keyword_coverage"] < 70:
                issues.append(f"Keyword coverage low: {checks['keyword_coverage']}%")
        else:
            checks["keyword_coverage"] = 80.0

        # Readability (sentence length heuristic)
        sentences = re.split(r"[.!?]+", resume.get("summary", ""))
        avg_len = sum(len(s.split()) for s in sentences if s.strip()) / max(len(sentences), 1)
        checks["readability"] = avg_len <= 25
        if not checks["readability"]:
            issues.append("Summary sentences may be too long")

        # Action verbs
        verbs_found = sum(1 for v in self.ACTION_VERBS if v in text)
        checks["action_verbs"] = min(100, verbs_found * 20)
        if checks["action_verbs"] < 40:
            issues.append("Use more strong action verbs")

        # Passive voice
        passive_count = sum(1 for p in self.PASSIVE_INDICATORS if p in text)
        checks["passive_voice"] = passive_count == 0
        if passive_count > 0:
            issues.append("Reduce passive voice phrasing")

        # Length
        word_count = len(text.split())
        checks["length"] = 300 <= word_count <= 1200
        if not checks["length"]:
            issues.append(f"Resume length ({word_count} words) outside optimal range")

        # Duplicate content
        skills = resume.get("skills", [])
        checks["duplicate_content"] = len(skills) == len(set(str(s).lower() for s in skills))
        if not checks["duplicate_content"]:
            issues.append("Duplicate skills detected")

        # Consistency
        checks["consistency"] = bool(resume.get("summary")) and bool(skills)

        scores = [v for k, v in checks.items() if isinstance(v, (int, float)) and k != "keyword_coverage"]
        if isinstance(checks.get("keyword_coverage"), (int, float)):
            scores.append(checks["keyword_coverage"])
        bool_scores = [100 if v else 0 for k, v in checks.items() if isinstance(v, bool)]
        overall = (sum(scores) + sum(bool_scores)) / max(len(scores) + len(bool_scores), 1)

        return {
            "checks": checks,
            "passed": len(issues) == 0 and overall >= 70,
            "overall_score": round(overall, 1),
            "issues": issues,
        }

    def evaluate_cover_letter(
        self,
        content: str,
        company: str,
        role: str,
        job_keywords: list[str] | None = None,
    ) -> dict[str, Any]:
        text = content.lower()
        checks: dict[str, Any] = {}
        issues: list[str] = []

        checks["grammar"] = len(content) > 50 and content[0].isupper()
        checks["personalization"] = company.lower() in text or role.lower() in text
        checks["tone"] = not any(w in text for w in ["hey", "lol", "!!!"])
        checks["role_alignment"] = role.lower() in text
        checks["readability"] = 450 <= len(content.split()) <= 650
        checks["company_customization"] = company.lower() in text
        checks["professional_quality"] = not any(w in text for w in ["awesome", "super excited"])

        if job_keywords:
            matched = sum(1 for k in job_keywords if k.lower() in text)
            checks["keyword_alignment"] = round(matched / max(len(job_keywords), 1) * 100, 1)
        else:
            checks["keyword_alignment"] = 70.0

        for name, passed in checks.items():
            if isinstance(passed, bool) and not passed:
                issues.append(f"Failed check: {name}")

        numeric = [v for v in checks.values() if isinstance(v, (int, float))]
        bool_vals = [100 if v else 0 for v in checks.values() if isinstance(v, bool)]
        overall = (sum(numeric) + sum(bool_vals)) / max(len(numeric) + len(bool_vals), 1)

        return {
            "checks": checks,
            "passed": len(issues) <= 2 and overall >= 65,
            "overall_score": round(overall, 1),
            "issues": issues,
            "scores": {
                "relevance": checks.get("role_alignment", False) and 85 or 50,
                "personalization": checks.get("personalization", False) and 90 or 55,
                "grammar": checks.get("grammar", False) and 95 or 60,
                "readability": checks.get("readability", False) and 88 or 55,
                "professionalism": checks.get("professional_quality", False) and 92 or 60,
                "keyword_alignment": checks.get("keyword_alignment", 70),
            },
        }

    def score_cover_letter(self, content: str, company: str, role: str, keywords: list[str]) -> dict[str, float]:
        eval_result = self.evaluate_cover_letter(content, company, role, keywords)
        return eval_result["scores"]
