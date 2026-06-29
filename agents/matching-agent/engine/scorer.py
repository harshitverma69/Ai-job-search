"""Explainable job–profile matching (ported from legacy JobMatchingService)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MatchBreakdown(BaseModel):
    skill_overlap: float = 0.0
    experience_fit: float = 0.0
    location_preference: float = 0.0
    salary_fit: float = 0.0
    employment_type: float = 0.0
    seniority: float = 0.0
    required_technologies: float = 0.0
    nice_to_have: float = 0.0


class ProfileForMatch(BaseModel):
    skills: list[str] = Field(default_factory=list)
    years_experience: int = 0
    preferred_locations: list[str] = Field(default_factory=list)
    salary_min: float | None = None
    work_mode: str = ""
    employment_type: str = ""


class JobForMatch(BaseModel):
    job_id: str = ""
    title: str = ""
    company: str = ""
    location: str = ""
    seniority: str = ""
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    salary_max: float | None = None
    work_mode: str = ""
    employment_type: str = ""


MATCH_WEIGHTS = {
    "skill_overlap": 0.25,
    "experience_fit": 0.15,
    "location_preference": 0.10,
    "salary_fit": 0.10,
    "employment_type": 0.05,
    "seniority": 0.10,
    "required_technologies": 0.15,
    "nice_to_have": 0.10,
}


class JobMatchingScorer:
    """Compute explainable weighted match scores."""

    def compute(self, profile: ProfileForMatch, job: JobForMatch) -> tuple[float, MatchBreakdown, str]:
        profile_skills = {s.lower() for s in profile.skills}
        required = {s.lower() for s in job.required_skills}
        nice = {s.lower() for s in job.nice_to_have_skills}

        skill_overlap = self._skill_overlap(profile_skills, required, nice)
        experience_fit = self._experience_fit(profile.years_experience, job.seniority)
        location_score = self._location_fit(profile, job)
        salary_score = self._salary_fit(profile, job)
        employment_score = 1.0 if profile.employment_type and profile.employment_type == job.employment_type else 0.6
        required_tech = self._ratio(profile_skills, required) if required else 0.8
        nice_score = self._ratio(profile_skills, nice) if nice else 0.5

        breakdown = MatchBreakdown(
            skill_overlap=round(skill_overlap, 2),
            experience_fit=round(experience_fit, 2),
            location_preference=round(location_score, 2),
            salary_fit=round(salary_score, 2),
            employment_type=round(employment_score, 2),
            seniority=round(experience_fit, 2),
            required_technologies=round(required_tech, 2),
            nice_to_have=round(nice_score, 2),
        )

        overall = sum(getattr(breakdown, k) * w for k, w in MATCH_WEIGHTS.items())
        explanation = self._build_explanation(breakdown, profile, job)
        return round(overall * 100, 1), breakdown, explanation

    def _skill_overlap(self, profile_skills: set[str], required: set[str], nice: set[str]) -> float:
        if not required and not nice:
            return 0.7
        req_score = self._ratio(profile_skills, required) if required else 1.0
        nice_score = self._ratio(profile_skills, nice) if nice else 0.5
        return req_score * 0.7 + nice_score * 0.3

    @staticmethod
    def _ratio(profile_skills: set[str], target: set[str]) -> float:
        if not target:
            return 1.0
        return len(profile_skills & target) / len(target)

    @staticmethod
    def _experience_fit(years: int, seniority: str | None) -> float:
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

    @staticmethod
    def _location_fit(profile: ProfileForMatch, job: JobForMatch) -> float:
        if profile.work_mode and job.work_mode and profile.work_mode == job.work_mode:
            return 1.0
        prefs = [loc.lower() for loc in profile.preferred_locations]
        if not prefs or not job.location:
            return 0.7
        job_loc = job.location.lower()
        if any(p in job_loc or job_loc in p for p in prefs):
            return 1.0
        if "remote" in job_loc and profile.work_mode.lower() == "remote":
            return 1.0
        return 0.4

    @staticmethod
    def _salary_fit(profile: ProfileForMatch, job: JobForMatch) -> float:
        if profile.salary_min is None or job.salary_max is None:
            return 0.7
        if job.salary_max >= profile.salary_min:
            return 1.0
        gap = profile.salary_min - job.salary_max
        return max(0.2, 1 - gap / max(profile.salary_min, 1))

    @staticmethod
    def _build_explanation(breakdown: MatchBreakdown, profile: ProfileForMatch, job: JobForMatch) -> str:
        parts: list[str] = []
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

        return " ".join(parts)
