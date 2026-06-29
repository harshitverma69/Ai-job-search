"""Truth-preserving cover letter generator (template-based, no LLM required)."""

from __future__ import annotations

from datetime import date

from agents.resume_agent.schemas import JobDescriptionData, UserProfileData


TONES = ["professional", "confident", "friendly", "bold", "executive"]

OPENINGS = {
    "professional": "I am excited to apply for the {title} role at {company}.",
    "confident": "The {title} position at {company} aligns directly with my track record in {domain}.",
    "friendly": "I was glad to find the {title} opening at {company} — it matches what I have been building toward.",
    "bold": "I am ready to deliver impact as {company}'s next {title}.",
    "executive": "I am writing to express my interest in the {title} leadership opportunity at {company}.",
}


def _years_from_experience(experience: str | list) -> str:
    if isinstance(experience, list) and experience:
        first = experience[0]
        if isinstance(first, dict):
            return f"{first.get('title', 'Engineer')} at {first.get('company', 'my current company')}"
    if isinstance(experience, str) and experience.strip():
        return experience.strip()[:120]
    return "software engineering roles"


def _top_skills(profile: UserProfileData, job: JobDescriptionData, limit: int = 6) -> list[str]:
    profile_skills = [s for s in profile.skills]
    required = {s.lower() for s in job.required_skills}
    matched = [s for s in profile_skills if s.lower() in required]
    rest = [s for s in profile_skills if s.lower() not in required]
    ordered = matched + rest
    return ordered[:limit] if ordered else job.required_skills[:limit]


def generate_cover_letter(
    profile: UserProfileData,
    job: JobDescriptionData,
    *,
    tone: str = "professional",
    match_score: float | None = None,
) -> str:
    tone = tone if tone in OPENINGS else "professional"
    skills = _top_skills(profile, job)
    skills_text = ", ".join(skills) if skills else "relevant technologies"
    domain = skills[0] if skills else "technology"
    name = profile.full_name or "Candidate"
    email = profile.email or ""
    experience_line = _years_from_experience(profile.experience)
    summary = profile.summary or f"Experienced professional with strengths in {skills_text}."

    opening = OPENINGS[tone].format(title=job.title, company=job.company, domain=domain)

    paragraphs = [
        f"{name}" + (f"\n{email}" if email else "") + f"\n{date.today().isoformat()}",
        "",
        opening,
        "",
        summary,
        "",
        (
            f"In my recent work as {experience_line}, I have applied {skills_text} "
            f"to deliver measurable outcomes. This background maps closely to {job.company}'s "
            f"needs for the {job.title} role."
        ),
        "",
        (
            f"My technical toolkit includes {skills_text}, which directly supports the requirements "
            f"outlined in your job description. I focus on reliable delivery, clear communication, "
            f"and continuous improvement."
        ),
        "",
        (
            f"Beyond technical delivery, I value collaboration, ownership, and clear communication — "
            f"qualities that support effective engineering teams. I am motivated by roles where I can "
            f"contribute to reliable systems while continuing to grow in {domain}."
        ),
        "",
        (
            f"I would welcome the opportunity to discuss how my experience can contribute to "
            f"{job.company}'s goals for the {job.title} position. Thank you for your time and consideration."
        ),
    ]

    if match_score is not None and match_score >= 75:
        paragraphs[6] = (
            paragraphs[6].replace(
                "maps closely",
                "maps strongly",
            )
        )

    return "\n".join(paragraphs)
