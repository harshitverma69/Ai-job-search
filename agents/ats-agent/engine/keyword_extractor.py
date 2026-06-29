"""Keyword extraction from job descriptions using NLP heuristics + embedding similarity."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from agents.ats_agent.engine.embeddings import cosine_similarity, text_embedding
from agents.resume_agent.schemas import ExtractedKeywords, JobDescriptionData

SOFT_SKILL_CATALOG = (
    "communication",
    "leadership",
    "teamwork",
    "collaboration",
    "problem solving",
    "analytical",
    "mentoring",
    "ownership",
    "adaptability",
    "stakeholder management",
)

TOOL_CATALOG = (
    "Jira",
    "Confluence",
    "Git",
    "GitHub",
    "GitLab",
    "Jenkins",
    "Terraform",
    "Ansible",
    "Datadog",
    "Grafana",
    "Figma",
    "Slack",
)

TECH_CATALOG = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "Go",
    "Rust",
    "C++",
    "FastAPI",
    "Django",
    "Flask",
    "Spring Boot",
    "React",
    "Node.js",
    "MongoDB",
    "PostgreSQL",
    "Redis",
    "Kafka",
    "Docker",
    "Kubernetes",
    "AWS",
    "GCP",
    "Azure",
    "Machine Learning",
    "LLM",
    "Microservices",
    "REST",
    "GraphQL",
)

DOMAIN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("fintech", re.compile(r"\b(fintech|payments|banking|trading)\b", re.I)),
    ("healthcare", re.compile(r"\b(healthcare|hipaa|clinical|medical)\b", re.I)),
    ("ecommerce", re.compile(r"\b(e-?commerce|retail|marketplace)\b", re.I)),
    ("saas", re.compile(r"\b(saas|b2b|subscription)\b", re.I)),
    ("data platform", re.compile(r"\b(data platform|data pipeline|etl|warehouse)\b", re.I)),
)

STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "you",
    "our",
    "will",
    "have",
    "this",
    "that",
    "from",
    "your",
    "are",
    "able",
    "work",
    "team",
    "role",
    "years",
    "experience",
    "required",
    "preferred",
    "including",
    "using",
    "build",
    "strong",
}


def _catalog_hits(text: str, catalog: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    for item in catalog:
        if item.lower() in lowered:
            hits.append(item)
    return hits


def _tokenize(description: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z+#.]{2,}", description.lower())
    return [token for token in tokens if token not in STOP_WORDS and len(token) > 2]


def _frequency_keywords(description: str, limit: int = 15) -> list[str]:
    counts = Counter(_tokenize(description))
    return [word for word, _ in counts.most_common(limit)]


def _semantic_candidates(description: str, catalog: tuple[str, ...], threshold: float = 0.35) -> list[str]:
    description_vector = text_embedding(description)
    selected: list[str] = []
    for item in catalog:
        score = cosine_similarity(description_vector, text_embedding(item))
        if score >= threshold:
            selected.append(item)
    return selected


def extract_keywords(job: JobDescriptionData) -> ExtractedKeywords:
    text = f"{job.title}\n{job.description}\n{' '.join(job.required_skills)}\n{' '.join(job.nice_to_have)}"

    hard_from_required = list(job.required_skills)
    hard_from_nice = list(job.nice_to_have)
    tech_hits = _catalog_hits(text, TECH_CATALOG)
    tool_hits = _catalog_hits(text, TOOL_CATALOG)
    soft_hits = _catalog_hits(text, SOFT_SKILL_CATALOG)

    semantic_tech = _semantic_candidates(job.description, TECH_CATALOG)
    freq_terms = _frequency_keywords(job.description)

    domain_terms: list[str] = []
    for label, pattern in DOMAIN_PATTERNS:
        if pattern.search(text):
            domain_terms.append(label)

    hard_skills = _dedupe(hard_from_required + hard_from_nice + tech_hits + freq_terms[:8])
    technologies = _dedupe(tech_hits + semantic_tech)
    tools = _dedupe(tool_hits)
    soft_skills = _dedupe(soft_hits)

    return ExtractedKeywords(
        hard_skills=hard_skills,
        soft_skills=soft_skills,
        tools=tools,
        technologies=technologies,
        domain_terms=domain_terms,
    )


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        key = value.lower().strip()
        if not key or key in seen:
            continue
        seen.add(key)
        ordered.append(value.strip())
    return ordered


def cache_key_for_job(job: JobDescriptionData) -> str:
    payload = job.model_dump_json()
    return hashlib.sha256(payload.encode()).hexdigest()
