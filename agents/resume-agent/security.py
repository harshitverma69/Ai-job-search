"""Sanitize user profile and job descriptions — mitigate prompt injection."""

import re

from agents.resume_agent.schemas import JobDescriptionData, UserProfileData

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_SCRIPT_TAG = re.compile(r"<\s*script\b", re.IGNORECASE)
_INSTRUCTION_PATTERN = re.compile(
    r"(?i)(ignore (all )?(previous|prior) instructions|system prompt|you are now|"
    r"disregard (the )?above|act as|jailbreak|do not follow)"
)


def sanitize_text(value: str, max_length: int = 20_000) -> str:
    cleaned = _CONTROL_CHARS.sub("", value or "")
    cleaned = _SCRIPT_TAG.sub("", cleaned)
    cleaned = _INSTRUCTION_PATTERN.sub("[filtered]", cleaned)
    return cleaned.strip()[:max_length]


def sanitize_list(values: list[str], max_length: int = 500) -> list[str]:
    return [sanitize_text(item, max_length=max_length) for item in values if item and item.strip()]


def sanitize_user_profile(profile: UserProfileData) -> UserProfileData:
    experience = profile.experience
    if isinstance(experience, str):
        experience = sanitize_text(experience)
    elif isinstance(experience, list):
        experience = [
            {
                **entry,
                "title": sanitize_text(str(entry.get("title", "")), 200),
                "company": sanitize_text(str(entry.get("company", "")), 200),
                "bullets": sanitize_list([str(b) for b in entry.get("bullets", [])]),
            }
            for entry in experience
            if isinstance(entry, dict)
        ]

    projects: list[str | dict] = []
    for project in profile.projects:
        if isinstance(project, str):
            projects.append(sanitize_text(project))
        elif isinstance(project, dict):
            projects.append(
                {
                    **project,
                    "name": sanitize_text(str(project.get("name", "")), 200),
                    "description": sanitize_text(str(project.get("description", "")), 2000),
                }
            )

    return profile.model_copy(
        update={
            "full_name": sanitize_text(profile.full_name, 200),
            "email": sanitize_text(profile.email, 320),
            "skills": sanitize_list(profile.skills, 120),
            "experience": experience,
            "projects": projects,
            "education": sanitize_text(profile.education, 2000),
            "certifications": sanitize_list(profile.certifications, 200),
            "summary": sanitize_text(profile.summary, 4000),
        }
    )


def sanitize_job_description(job: JobDescriptionData) -> JobDescriptionData:
    return job.model_copy(
        update={
            "title": sanitize_text(job.title, 300),
            "company": sanitize_text(job.company, 300),
            "description": sanitize_text(job.description),
            "required_skills": sanitize_list(job.required_skills, 120),
            "nice_to_have": sanitize_list(job.nice_to_have, 120),
        }
    )
