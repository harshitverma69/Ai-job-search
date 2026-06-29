"""Enrich normalized jobs with skills, seniority, salary, category, and embeddings."""

import hashlib
import re

from agents.job_search_agent.pipeline.filter import _detect_seniority
from agents.job_search_agent.schemas import NormalizedJob

SKILL_CATALOG = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "Go",
    "Rust",
    "FastAPI",
    "Django",
    "React",
    "Node.js",
    "MongoDB",
    "PostgreSQL",
    "Redis",
    "Docker",
    "Kubernetes",
    "AWS",
    "GCP",
    "Azure",
    "Machine Learning",
    "LLM",
)

CATEGORY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("backend", ("backend", "api", "microservice", "fastapi", "django")),
    ("frontend", ("frontend", "react", "vue", "angular", "ui")),
    ("fullstack", ("full stack", "fullstack")),
    ("data", ("data engineer", "analytics", "etl", "spark")),
    ("ml", ("machine learning", "ml engineer", "llm", "ai engineer")),
    ("devops", ("devops", "sre", "platform", "kubernetes")),
    ("mobile", ("android", "ios", "flutter", "mobile")),
)


def extract_skills(description: str, existing: list[str]) -> list[str]:
    text = description.lower()
    found = {skill.lower(): skill for skill in existing}
    for skill in SKILL_CATALOG:
        if skill.lower() in text:
            found[skill.lower()] = skill
    return sorted(found.values())


def infer_category(title: str, description: str) -> str:
    text = f"{title} {description}".lower()
    for category, keywords in CATEGORY_RULES:
        if any(keyword in text for keyword in keywords):
            return category
    return "general"


def estimate_salary(job: NormalizedJob) -> str:
    if job.salary_range:
        return job.salary_range
    seniority = job.seniority or _detect_seniority(job.title, job.description)
    estimates = {
        "intern": "$40k - $70k",
        "junior": "$70k - $110k",
        "mid": "$110k - $150k",
        "senior": "$150k - $210k",
        "executive": "$200k - $350k",
    }
    return estimates.get(seniority, "$90k - $140k")


def generate_embedding(text: str, *, dimensions: int = 32) -> list[float]:
    digest = hashlib.sha256(text.encode()).digest()
    values = [((digest[i % len(digest)] / 255.0) * 2.0) - 1.0 for i in range(dimensions)]
    return values


def enrich_job(job: NormalizedJob) -> NormalizedJob:
    seniority = _detect_seniority(job.title, job.description)
    skills = extract_skills(job.description, job.skills_required)
    category = infer_category(job.title, job.description)
    salary = estimate_salary(
        job.model_copy(update={"seniority": seniority, "skills_required": skills})
    )
    embedding_text = f"{job.title} {job.company} {job.description} {' '.join(skills)}"
    vector = generate_embedding(embedding_text)
    return job.model_copy(
        update={
            "seniority": seniority,
            "skills_required": skills,
            "category": category,
            "salary_range": salary,
            "embedding_vector": vector,
            "embedding_ready": True,
        }
    )


def enrich_jobs(jobs: list[NormalizedJob]) -> list[NormalizedJob]:
    return [enrich_job(job) for job in jobs]
