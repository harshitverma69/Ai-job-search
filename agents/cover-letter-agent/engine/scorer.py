"""Cover letter quality scoring (ported from legacy EvaluationPipeline)."""

from __future__ import annotations

import re


class CoverLetterScorer:
    ACTION_VERBS = {
        "achieved", "built", "delivered", "designed", "developed", "implemented",
        "improved", "led", "optimized", "reduced", "scaled", "shipped", "architected",
    }

    def score(self, content: str, company: str, role: str, keywords: list[str]) -> dict[str, float]:
        result = self.evaluate(content, company, role, keywords)
        return result["scores"]

    def evaluate(
        self,
        content: str,
        company: str,
        role: str,
        job_keywords: list[str] | None = None,
    ) -> dict:
        text = content.lower()
        checks: dict = {}
        issues: list[str] = []

        checks["grammar"] = len(content) > 50 and content[0].isupper()
        checks["personalization"] = company.lower() in text or role.lower() in text
        checks["tone"] = not any(w in text for w in ["hey", "lol", "!!!"])
        checks["role_alignment"] = role.lower() in text
        word_count = len(content.split())
        checks["readability"] = 120 <= word_count <= 700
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

        numeric = [
            v for v in checks.values()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        ]
        bool_vals = [100 if v else 0 for v in checks.values() if isinstance(v, bool)]
        overall = (sum(numeric) + sum(bool_vals)) / max(len(numeric) + len(bool_vals), 1)

        return {
            "checks": checks,
            "passed": len(issues) <= 2 and overall >= 65,
            "overall_score": round(overall, 1),
            "issues": issues,
            "scores": {
                "relevance": 85 if checks.get("role_alignment") else 50,
                "personalization": 90 if checks.get("personalization") else 55,
                "grammar": 95 if checks.get("grammar") else 60,
                "readability": 88 if checks.get("readability") else 55,
                "professionalism": 92 if checks.get("professional_quality") else 60,
                "keyword_alignment": checks.get("keyword_alignment", 70),
            },
        }
