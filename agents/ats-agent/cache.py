"""Job description embedding cache for repeated ATS scoring."""

from __future__ import annotations

from agents.ats_agent.engine.embeddings import text_embedding
from agents.ats_agent.engine.keyword_extractor import cache_key_for_job, extract_keywords
from agents.resume_agent.schemas import ExtractedKeywords, JobDescriptionData


class JobEmbeddingCache:
    def __init__(self) -> None:
        self._keyword_cache: dict[str, ExtractedKeywords] = {}
        self._embedding_cache: dict[str, list[float]] = {}

    def get_keywords(self, job: JobDescriptionData) -> ExtractedKeywords:
        key = cache_key_for_job(job)
        cached = self._keyword_cache.get(key)
        if cached:
            return cached
        extracted = extract_keywords(job)
        self._keyword_cache[key] = extracted
        return extracted

    def get_embedding(self, job: JobDescriptionData) -> list[float]:
        key = cache_key_for_job(job)
        cached = self._embedding_cache.get(key)
        if cached:
            return cached
        text = f"{job.title} {job.company} {job.description}"
        vector = text_embedding(text)
        self._embedding_cache[key] = vector
        return vector

    def clear(self) -> None:
        self._keyword_cache.clear()
        self._embedding_cache.clear()
