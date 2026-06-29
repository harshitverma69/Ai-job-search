from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agents.apply_agent import ApplyAgent
    from agents.ats_agent import ATSAgent
    from agents.cover_letter_agent import CoverLetterAgent
    from agents.interview_prep_agent import InterviewPrepAgent
    from agents.job_search_agent import JobSearchAgent
    from agents.matching_agent import MatchingAgent
    from agents.memory_agent import MemoryAgent
    from agents.reflection_agent import ReflectionAgent
    from agents.self_improvement_agent import SelfImprovementAgent
    from agents.resume_agent import ResumeAgent


def build_agent_registry() -> dict[str, type]:
    from agents.apply_agent import ApplyAgent
    from agents.ats_agent import ATSAgent
    from agents.cover_letter_agent import CoverLetterAgent
    from agents.interview_prep_agent import InterviewPrepAgent
    from agents.job_search_agent import JobSearchAgent
    from agents.matching_agent import MatchingAgent
    from agents.memory_agent import MemoryAgent
    from agents.reflection_agent import ReflectionAgent
    from agents.self_improvement_agent import SelfImprovementAgent
    from agents.resume_agent import ResumeAgent

    return {
        "job_search": JobSearchAgent,
        "matching": MatchingAgent,
        "resume": ResumeAgent,
        "ats": ATSAgent,
        "cover_letter": CoverLetterAgent,
        "apply": ApplyAgent,
        "memory": MemoryAgent,
        "reflection": ReflectionAgent,
        "self_improvement": SelfImprovementAgent,
        "interview_prep": InterviewPrepAgent,
    }


AGENT_REGISTRY: dict[str, type] | None = None


def get_agent_registry() -> dict[str, type]:
    global AGENT_REGISTRY
    if AGENT_REGISTRY is None:
        AGENT_REGISTRY = build_agent_registry()
    return AGENT_REGISTRY


__all__ = ["AGENT_REGISTRY", "build_agent_registry", "get_agent_registry"]
