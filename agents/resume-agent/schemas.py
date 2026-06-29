"""Internal schemas for Resume + ATS pipeline."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ResumeMode(StrEnum):
    GENERATE = "GENERATE"
    OPTIMIZE = "OPTIMIZE"
    ITERATE = "ITERATE"


class UserProfileData(BaseModel):
    full_name: str = ""
    email: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: str | list[dict[str, Any]] = ""
    projects: list[str | dict[str, Any]] = Field(default_factory=list)
    education: str = ""
    certifications: list[str] = Field(default_factory=list)
    summary: str = ""


class JobDescriptionData(BaseModel):
    title: str = ""
    company: str = ""
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)


class ResumeContent(BaseModel):
    content_markdown: str = ""
    pdf_url: str = ""
    docx_url: str = ""
    version: int = 0


class ATSBreakdown(BaseModel):
    keywords: float = 0.0
    skills: float = 0.0
    experience: float = 0.0
    formatting: float = 0.0
    readability: float = 0.0


class ATSAnalysis(BaseModel):
    score: float = 0.0
    breakdown: ATSBreakdown = Field(default_factory=ATSBreakdown)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class ExtractedKeywords(BaseModel):
    hard_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    domain_terms: list[str] = Field(default_factory=list)

    @property
    def all_keywords(self) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for bucket in (
            self.hard_skills,
            self.tools,
            self.technologies,
            self.domain_terms,
            self.soft_skills,
        ):
            for keyword in bucket:
                key = keyword.lower()
                if key not in seen:
                    seen.add(key)
                    ordered.append(keyword)
        return ordered


class IterationResult(BaseModel):
    resume: ResumeContent
    ats_analysis: ATSAnalysis
    iterations: int = 0
