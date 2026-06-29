from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agents.ats_agent.agent import ATSAgent

__all__ = ["ATSAgent"]


def __getattr__(name: str):
    if name == "ATSAgent":
        from agents.ats_agent.agent import ATSAgent

        return ATSAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
