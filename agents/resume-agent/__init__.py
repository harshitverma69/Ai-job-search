from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agents.resume_agent.agent import ResumeAgent

__all__ = ["ResumeAgent"]


def __getattr__(name: str):
    if name == "ResumeAgent":
        from agents.resume_agent.agent import ResumeAgent

        return ResumeAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
