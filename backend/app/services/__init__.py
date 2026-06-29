import json
import re
from typing import Any

from app.ai.tracking import LangfuseTracker
from app.domain.models import Job, UserProfile
from app.domain.schemas import MatchBreakdown


class JobMatchingService:
    """Compute explainable job match scores."""

    def compute(self, profile: UserProfile, job: Job) -> tuple[float, MatchBreakdown, str]:
        profile_skills = {s.lower() for s in (profile.skills or [])}
        required = {s.lower() for s in (job.required_skills or [])}
        nice = {s.lower() for s in (job.nice_to_have_skills or [])}

        skill_overlap = self._skill_overlap(profile_skills, required, nice)
        experience_fit = self._experience_fit(profile.years_experience, job.seniority)
        location_score = self._location_fit(profile, job)
        salary_score = self._salary_fit(profile, job)
        employment_score = 1.0 if profile.employment_type == job.employment_type else 0.6
        seniority_score = experience_fit
        required_tech = self._ratio(profile_skills, required) if required else 0.8
        nice_score = self._ratio(profile_skills, nice) if nice else 0.5

        breakdown = MatchBreakdown(
            skill_overlap=round(skill_overlap, 2),
            experience_fit=round(experience_fit, 2),
            location_preference=round(location_score, 2),
            salary_fit=round(salary_score, 2),
            employment_type=round(employment_score, 2),
            seniority=round(seniority_score, 2),
            required_technologies=round(required_tech, 2),
            nice_to_have=round(nice_score, 2),
        )

        weights = {
            "skill_overlap": 0.25,
            "experience_fit": 0.15,
            "location_preference": 0.10,
            "salary_fit": 0.10,
            "employment_type": 0.05,
            "seniority": 0.10,
            "required_technologies": 0.15,
            "nice_to_have": 0.10,
        }

        overall = sum(getattr(breakdown, k) * w for k, w in weights.items())
        explanation = self._build_explanation(breakdown, profile, job)
        return round(overall * 100, 1), breakdown, explanation

    def _skill_overlap(self, profile_skills: set[str], required: set[str], nice: set[str]) -> float:
        if not required and not nice:
            return 0.7
        req_score = self._ratio(profile_skills, required) if required else 1.0
        nice_score = self._ratio(profile_skills, nice) if nice else 0.5
        return req_score * 0.7 + nice_score * 0.3

    def _ratio(self, profile_skills: set[str], target: set[str]) -> float:
        if not target:
            return 1.0
        matched = profile_skills & target
        return len(matched) / len(target)

    def _experience_fit(self, years: int, seniority: str | None) -> float:
        mapping = {"junior": (0, 2), "mid": (2, 5), "senior": (5, 10), "staff": (8, 20)}
        if not seniority:
            return 0.75
        level = seniority.lower()
        for key, (low, high) in mapping.items():
            if key in level:
                if low <= years <= high:
                    return 1.0
                if years < low:
                    return max(0.3, 1 - (low - years) * 0.15)
                return max(0.5, 1 - (years - high) * 0.1)
        return 0.7

    def _location_fit(self, profile: UserProfile, job: Job) -> float:
        if profile.work_mode and job.work_mode and profile.work_mode == job.work_mode:
            return 1.0
        prefs = [loc.lower() for loc in (profile.preferred_locations or [])]
        if not prefs or not job.location:
            return 0.7
        job_loc = job.location.lower()
        if any(p in job_loc or job_loc in p for p in prefs):
            return 1.0
        if "remote" in job_loc and profile.work_mode and profile.work_mode.value == "remote":
            return 1.0
        return 0.4

    def _salary_fit(self, profile: UserProfile, job: Job) -> float:
        if not profile.salary_min or not job.salary_max:
            return 0.7
        if job.salary_max >= profile.salary_min:
            return 1.0
        gap = profile.salary_min - job.salary_max
        return max(0.2, 1 - gap / max(profile.salary_min, 1))

    def _build_explanation(self, breakdown: MatchBreakdown, profile: UserProfile, job: Job) -> str:
        parts = []
        if breakdown.skill_overlap >= 0.7:
            parts.append(f"Strong skill alignment with {job.title} requirements.")
        elif breakdown.skill_overlap >= 0.4:
            parts.append("Moderate skill overlap; some gaps in required technologies.")
        else:
            parts.append("Limited skill overlap with this role's requirements.")

        if breakdown.experience_fit >= 0.8:
            parts.append(f"Your {profile.years_experience} years of experience fits the seniority level.")
        else:
            parts.append("Experience level may not fully match the role's seniority expectations.")

        if breakdown.location_preference >= 0.8:
            parts.append("Location and work mode preferences align well.")
        else:
            parts.append("Location or remote/hybrid preference is a partial mismatch.")

        if breakdown.salary_fit >= 0.8:
            parts.append("Salary range appears compatible with your expectations.")
        else:
            parts.append("Salary may be below your minimum expectation.")

        return " ".join(parts)


class ResumeService:
    """Generate tailored ATS-friendly resumes from master profile."""

    SYSTEM_PROMPT = (
        "You are an expert resume writer. Rewrite resume content for a specific job. "
        "NEVER invent experience, employers, or credentials. Only reorder, rephrase, "
        "and emphasize existing truthful information. Output valid JSON."
    )

    async def generate_tailored_resume(
        self, profile: UserProfile, job: Job
    ) -> dict[str, Any]:
        keywords = self._extract_keywords(job.description)
        master = profile.master_resume or {}

        prompt = f"""
Job Title: {job.title}
Company: {job.company}
Keywords: {', '.join(keywords)}
Required Skills: {', '.join(job.required_skills or [])}

Master Resume:
{json.dumps(master, indent=2)}

Return JSON with keys: summary, skills (ordered list), experience (reordered list),
projects (highlighted list), action_verbs_used (list).
"""
        response = await LangfuseTracker.complete(prompt, system=self.SYSTEM_PROMPT)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "summary": master.get("summary", ""),
                "skills": self._reorder_skills(profile.skills or [], keywords),
                "experience": master.get("experience", []),
                "projects": self._highlight_projects(profile.projects or [], keywords),
                "action_verbs_used": ["led", "built", "optimized", "delivered"],
                "raw_ai_response": response,
            }

    def _extract_keywords(self, description: str) -> list[str]:
        tokens = re.findall(r"[A-Za-z+#.]{2,}", description.lower())
        stop = {"the", "and", "for", "with", "you", "our", "will", "have", "this", "that"}
        freq: dict[str, int] = {}
        for token in tokens:
            if token not in stop:
                freq[token] = freq.get(token, 0) + 1
        return [k for k, _ in sorted(freq.items(), key=lambda x: -x[1])[:20]]

    def _reorder_skills(self, skills: list[str], keywords: list[str]) -> list[str]:
        keyword_set = set(keywords)
        prioritized = [s for s in skills if s.lower() in keyword_set]
        rest = [s for s in skills if s.lower() not in keyword_set]
        return prioritized + rest

    def _highlight_projects(self, projects: list[dict], keywords: list[str]) -> list[dict]:
        keyword_set = set(keywords)

        def score(project: dict) -> int:
            text = json.dumps(project).lower()
            return sum(1 for k in keyword_set if k in text)

        return sorted(projects, key=score, reverse=True)


class ATSService:
    """Analyze and score resume ATS compatibility."""

    ACTION_VERBS = {
        "achieved", "built", "delivered", "designed", "developed", "implemented",
        "improved", "led", "optimized", "reduced", "scaled", "shipped",
    }

    async def analyze(self, resume_content: dict[str, Any], job: Job) -> dict[str, Any]:
        keywords = set(re.findall(r"[A-Za-z+#.]{2,}", job.description.lower()))
        resume_text = json.dumps(resume_content).lower()
        resume_tokens = set(re.findall(r"[A-Za-z+#.]{2,}", resume_text))

        required = {s.lower() for s in (job.required_skills or [])}
        missing = sorted(required - resume_tokens)
        matched = len(required & resume_tokens)
        keyword_score = matched / len(required) if required else 0.8

        verbs_found = [v for v in self.ACTION_VERBS if v in resume_text]
        verb_score = min(1.0, len(verbs_found) / 5)

        sections = ["summary", "skills", "experience", "projects"]
        completeness = sum(1 for s in sections if resume_content.get(s)) / len(sections)

        ats_score = round((keyword_score * 0.5 + verb_score * 0.2 + completeness * 0.3) * 100, 1)

        suggestions = []
        if missing:
            suggestions.append(f"Add missing keywords: {', '.join(missing[:8])}")
        if verb_score < 0.6:
            suggestions.append("Use stronger action verbs at the start of bullet points.")
        if completeness < 1.0:
            suggestions.append("Ensure all resume sections (summary, skills, experience, projects) are complete.")
        suggestions.append("Use standard section headings and avoid tables/columns for ATS parsers.")

        return {
            "ats_score": ats_score,
            "missing_keywords": missing,
            "formatting_issues": [] if completeness == 1.0 else ["Incomplete sections detected"],
            "readability_score": round((verb_score + completeness) / 2 * 100, 1),
            "suggestions": suggestions,
            "optimized_summary": resume_content.get("summary"),
        }


class CoverLetterService:
    async def generate(
        self,
        profile: UserProfile,
        job: Job,
        tone: str = "professional",
        *,
        match_score: float | None = None,
        company_context: str = "",
        candidate_name: str | None = None,
        candidate_email: str | None = None,
    ) -> dict[str, Any]:
        from app.ai.prompts.cover_letter import COVER_LETTER_SYSTEM_PROMPT, build_cover_letter_prompt

        if match_score is None:
            match_score, _, _ = JobMatchingService().compute(profile, job)

        prompt = build_cover_letter_prompt(
            profile,
            job,
            tone=tone,
            match_score=match_score,
            company_context=company_context,
            candidate_name=candidate_name,
            candidate_email=candidate_email,
        )
        content = await LangfuseTracker.complete(prompt, system=COVER_LETTER_SYSTEM_PROMPT)
        highlights = [
            f"Tailored for {job.company}",
            f"Highlights {job.title} requirements",
            f"Tone: {tone}",
            f"Match-informed narrative ({match_score:.0f}/100)",
        ]
        return {"content": content.strip(), "highlights": highlights, "match_score": match_score}


class OutreachService:
    TEMPLATES = {
        "cold_email": "Write a concise cold email to a recruiter about {title} at {company}.",
        "linkedin_connect": "Write a LinkedIn connection request note (300 chars max) for {title} at {company}.",
        "follow_up": "Write a follow-up email one week after applying to {title} at {company}.",
        "thank_you": "Write a thank-you email after an interview for {title} at {company}.",
    }

    async def generate_messages(self, profile: UserProfile, job: Job, message_types: list[str]) -> list[dict]:
        messages = []
        for msg_type in message_types:
            template = self.TEMPLATES.get(msg_type, self.TEMPLATES["cold_email"])
            prompt = template.format(title=job.title, company=job.company)
            prompt += f"\nCandidate: {profile.full_name if hasattr(profile, 'full_name') else 'Applicant'}"
            body = await LangfuseTracker.complete(prompt)
            messages.append({
                "message_type": msg_type,
                "subject": f"Regarding {job.title} at {job.company}" if msg_type != "linkedin_connect" else None,
                "body": body.strip(),
            })
        return messages


class SkillGapService:
    async def analyze(self, profile: UserProfile, job: Job) -> dict[str, Any]:
        profile_skills = {s.lower() for s in (profile.skills or [])}
        required = [s for s in (job.required_skills or []) if s.lower() not in profile_skills]
        nice = [s for s in (job.nice_to_have_skills or []) if s.lower() not in profile_skills]

        missing = list(dict.fromkeys(required + nice))
        roadmap = [
            {"skill": skill, "priority": "high" if skill in required else "medium", "weeks": 4 if skill in required else 2}
            for skill in missing[:10]
        ]
        certs = []
        for skill in missing[:5]:
            if skill.lower() in {"aws", "azure", "gcp", "kubernetes", "security"}:
                certs.append(f"{skill} certification")

        prompt = f"""
Rank these missing skills by career impact for a {job.title} role: {missing}
Return JSON list of objects with skill, priority (1-5), reason.
"""
        ranking_raw = await LangfuseTracker.complete(prompt, system="Return valid JSON only.")
        try:
            priority_ranking = json.loads(ranking_raw)
        except json.JSONDecodeError:
            priority_ranking = roadmap

        return {
            "missing_skills": missing,
            "learning_roadmap": roadmap,
            "suggested_certifications": certs or ["Relevant platform certification for top missing skill"],
            "priority_ranking": priority_ranking,
        }


class InterviewPrepService:
    async def generate(self, profile: UserProfile, job: Job) -> dict[str, Any]:
        prompt = f"""
Prepare interview materials for {job.title} at {job.company}.
Job description excerpt: {job.description[:1500]}
Candidate skills: {', '.join(profile.skills or [])}

Return JSON with: company_research (string), technical_questions (list),
behavioral_questions (list), star_responses (list of {{question, response}}),
coding_topics (list), checklist (list).
"""
        response = await LangfuseTracker.complete(prompt, system="Return valid JSON only.")
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "company_research": f"{job.company} is hiring for {job.title}. Research their products, culture, and recent news.",
                "technical_questions": [
                    f"Explain your experience with {job.required_skills[0] if job.required_skills else 'core stack'}.",
                    "Describe a scalable system you designed.",
                    "How do you approach debugging production issues?",
                ],
                "behavioral_questions": [
                    "Tell me about a time you led a challenging project.",
                    "Describe a conflict with a teammate and how you resolved it.",
                ],
                "star_responses": [],
                "coding_topics": job.required_skills or ["Data structures", "System design"],
                "checklist": [
                    "Review job description",
                    "Prepare 3 STAR stories",
                    "Research company",
                    "Prepare questions for interviewer",
                ],
            }
