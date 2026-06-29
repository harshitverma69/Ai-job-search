"""Connector registry and factory."""

from agents.job_search_agent.connectors.ashby import AshbyConnector
from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.connectors.career_page import CareerPageConnector
from agents.job_search_agent.connectors.greenhouse import GreenhouseConnector
from agents.job_search_agent.connectors.indeed import IndeedConnector
from agents.job_search_agent.connectors.lever import LeverConnector
from agents.job_search_agent.connectors.linkedin import LinkedInConnector
from agents.job_search_agent.connectors.mock import MockJobConnector
from agents.job_search_agent.connectors.naukri import NaukriConnector
from agents.job_search_agent.connectors.wellfound import WellfoundConnector

CONNECTOR_REGISTRY: dict[str, type[BaseJobConnector]] = {
    "linkedin": LinkedInConnector,
    "indeed": IndeedConnector,
    "wellfound": WellfoundConnector,
    "naukri": NaukriConnector,
    "greenhouse": GreenhouseConnector,
    "lever": LeverConnector,
    "ashby": AshbyConnector,
    "career_page": CareerPageConnector,
    "mock": MockJobConnector,
}


def build_connectors(source_names: list[str], use_mock: bool = False) -> list[BaseJobConnector]:
    if use_mock:
        return [MockJobConnector()]
    connectors: list[BaseJobConnector] = []
    for name in source_names:
        cls = CONNECTOR_REGISTRY.get(name.lower())
        if cls:
            connectors.append(cls())
    return connectors
