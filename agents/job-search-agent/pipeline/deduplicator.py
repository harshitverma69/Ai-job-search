"""Deduplicate normalized jobs by title, company, URL, and optional embedding similarity."""

from difflib import SequenceMatcher
from urllib.parse import urlparse

from agents.job_search_agent.schemas import NormalizedJob

DEFAULT_TITLE_SIMILARITY_THRESHOLD = 0.88
DEFAULT_EMBEDDING_SIMILARITY_THRESHOLD = 0.92


def _normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip().lower())
    return f"{parsed.netloc}{parsed.path.rstrip('/')}"


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def embedding_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def is_duplicate(
    left: NormalizedJob,
    right: NormalizedJob,
    *,
    title_threshold: float = DEFAULT_TITLE_SIMILARITY_THRESHOLD,
    embedding_threshold: float = DEFAULT_EMBEDDING_SIMILARITY_THRESHOLD,
) -> bool:
    if left.company.lower().strip() != right.company.lower().strip():
        return False

    left_url = _normalize_url(left.apply_url)
    right_url = _normalize_url(right.apply_url)
    if left_url and right_url and left_url == right_url:
        return True

    similarity = title_similarity(left.title, right.title)
    if similarity >= title_threshold:
        return True

    if left.embedding_vector and right.embedding_vector:
        if embedding_similarity(left.embedding_vector, right.embedding_vector) >= embedding_threshold:
            return True

    return False


def deduplicate_jobs(
    jobs: list[NormalizedJob],
    *,
    title_threshold: float = DEFAULT_TITLE_SIMILARITY_THRESHOLD,
) -> tuple[list[NormalizedJob], int]:
    unique: list[NormalizedJob] = []
    removed = 0
    for job in jobs:
        if any(is_duplicate(job, existing, title_threshold=title_threshold) for existing in unique):
            removed += 1
            continue
        unique.append(job)
    return unique, removed
