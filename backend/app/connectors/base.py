from abc import ABC, abstractmethod
from typing import Any

from app.core.logging import get_logger
from app.domain.schemas import NormalizedJob

logger = get_logger(__name__)


class JobConnector(ABC):
    """Base class for job platform connectors. Respect platform ToS and robots.txt."""

    source: str

    @abstractmethod
    async def search(
        self,
        titles: list[str],
        locations: list[str],
        limit: int = 50,
        **kwargs: Any,
    ) -> list[NormalizedJob]:
        pass

    async def health_check(self) -> bool:
        return True


class MockJobConnector(JobConnector):
    """Returns sample jobs for development and testing."""

    def __init__(self, source: str) -> None:
        self.source = source

    async def search(
        self,
        titles: list[str],
        locations: list[str],
        limit: int = 50,
        **kwargs: Any,
    ) -> list[NormalizedJob]:
        from datetime import datetime, timezone

        from app.domain.models import EmploymentType, JobSource, WorkMode

        title = titles[0] if titles else "Software Engineer"
        location = locations[0] if locations else "Remote"
        try:
            source_enum = JobSource(self.source)
        except ValueError:
            source_enum = JobSource.LINKEDIN

        jobs = []
        for i in range(min(limit, 5)):
            jobs.append(
                NormalizedJob(
                    external_id=f"{self.source}-{title.replace(' ', '-').lower()}-{i}",
                    source=source_enum,
                    title=f"{title} {'Senior' if i == 0 else ''}".strip(),
                    company=f"TechCorp {i + 1}",
                    location=location,
                    work_mode=WorkMode.REMOTE if "remote" in location.lower() else WorkMode.HYBRID,
                    employment_type=EmploymentType.FULL_TIME,
                    salary_min=120000 + i * 10000,
                    salary_max=180000 + i * 10000,
                    salary_currency="USD",
                    description=(
                        f"We are hiring a {title} to build scalable systems using Python, FastAPI, "
                        f"PostgreSQL, and React. {5 + i}+ years experience preferred."
                    ),
                    required_skills=["Python", "FastAPI", "PostgreSQL", "React", "Docker"],
                    nice_to_have_skills=["Kubernetes", "AWS", "Redis", "TypeScript"],
                    seniority="senior" if i == 0 else "mid",
                    apply_url=f"https://example.com/{self.source}/jobs/{i}",
                    posted_at=datetime.now(timezone.utc),
                    raw_data={"mock": True, "connector": self.source},
                )
            )
        logger.info("mock_jobs_fetched", source=self.source, count=len(jobs))
        return jobs


class LinkedInConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("linkedin")


class IndeedConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("indeed")


class WellfoundConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("wellfound")


class GlassdoorConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("glassdoor")


class NaukriConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("naukri")


class InstahyreConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("instahyre")


class GreenhouseConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("greenhouse")


class LeverConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("lever")


class AshbyConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("ashhouse" if False else "ashby")


class CompanyCareerConnector(MockJobConnector):
    def __init__(self) -> None:
        super().__init__("company_career")


CONNECTOR_REGISTRY: dict[str, type[JobConnector]] = {
    "linkedin": LinkedInConnector,
    "indeed": IndeedConnector,
    "wellfound": WellfoundConnector,
    "glassdoor": GlassdoorConnector,
    "naukri": NaukriConnector,
    "instahyre": InstahyreConnector,
    "greenhouse": GreenhouseConnector,
    "lever": LeverConnector,
    "ashby": AshbyConnector,
    "company_career": CompanyCareerConnector,
}


def get_connector(source: str) -> JobConnector:
    connector_cls = CONNECTOR_REGISTRY.get(source, MockJobConnector)
    if connector_cls is MockJobConnector:
        return MockJobConnector(source)
    return connector_cls()
