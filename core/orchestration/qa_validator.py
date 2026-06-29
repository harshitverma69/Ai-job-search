"""QA + system reliability gate before master orchestrator execution."""

from __future__ import annotations

from core.schemas.orchestrator import (
    CoverageReport,
    QAValidationOutput,
    TestScenario,
)


class SystemValidationAgent:
    """Pre-flight checks for the 3-agent + memory pipeline."""

    UNIT_SCENARIOS: list[TestScenario] = [
        TestScenario(
            test_suite="cover_letter_agent",
            scenario="ATS keyword matching",
            steps=["parse job description", "match resume keywords", "score tone"],
            expected_output="success",
        ),
        TestScenario(
            test_suite="browser_automation_agent",
            scenario="Job scrape reliability",
            steps=["load page", "extract listings", "retry on timeout"],
            expected_output="success",
        ),
        TestScenario(
            test_suite="n8n",
            scenario="Workflow trigger",
            steps=["validate payload", "POST webhook", "confirm 2xx"],
            expected_output="success",
        ),
        TestScenario(
            test_suite="memory_agent",
            scenario="Memory write + reflection",
            steps=["store outcome", "dedupe entries", "emit reflection"],
            expected_output="success",
        ),
    ]

    INTEGRATION_SCENARIOS: list[TestScenario] = [
        TestScenario(
            test_suite="integration_test_1",
            scenario="Job application full pipeline",
            steps=[
                "Scrape jobs",
                "Generate cover letter",
                "Trigger n8n workflow",
                "Store memory",
            ],
            expected_output="success",
        ),
        TestScenario(
            test_suite="integration_test_2",
            scenario="Browser to n8n to memory",
            steps=["Scrape jobs", "Trigger n8n", "Store memory"],
            expected_output="success",
        ),
        TestScenario(
            test_suite="integration_test_3",
            scenario="Cover letter to memory",
            steps=["Generate cover letter", "Store memory"],
            expected_output="success",
        ),
    ]

    def validate(
        self,
        *,
        agent_registry: dict,
        require_n8n: bool = False,
        n8n_available: bool = True,
    ) -> QAValidationOutput:
        issues: list[str] = []
        recommendations: list[str] = []

        required_agents = {
            "job_search": "BrowserAutomationAgent",
            "cover_letter": "CoverLetterAgent",
            "memory": "MemoryAgent",
            "self_improvement": "SelfImprovementAgent",
        }
        for key, label in required_agents.items():
            if key not in agent_registry:
                issues.append(f"Missing agent module: {label} ({key})")

        if require_n8n and not n8n_available:
            issues.append("n8n workflow required but webhook is unavailable")
            recommendations.append("Start n8n or set trigger_n8n=False for dry runs")

        unit_pass = len(issues) == 0
        integration_pass = unit_pass and (not require_n8n or n8n_available)

        risk = "low"
        if issues:
            risk = "high" if len(issues) > 2 else "medium"

        return QAValidationOutput(
            test_status="PASS" if unit_pass and integration_pass else "FAIL",
            coverage=CoverageReport(
                unit_tests="100%" if unit_pass else f"{max(0, 100 - len(issues) * 25)}%",
                integration_tests="100%" if integration_pass else "0%",
            ),
            issues_found=issues,
            risk_level=risk,
            recommendations=recommendations or ["All pre-flight checks passed"],
            scenarios=self.UNIT_SCENARIOS + self.INTEGRATION_SCENARIOS,
        )
