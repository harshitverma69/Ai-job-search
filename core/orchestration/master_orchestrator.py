"""Master orchestrator — intent classification, task decomposition, ordered execution."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import httpx

from core.base_agent import AgentContext
from core.config import get_settings
from core.logger import get_logger
from core.orchestration.brain_observer import observe_and_learn
from core.orchestration.qa_validator import SystemValidationAgent
from core.schemas import CoverLetterInput, JobSearchInput, MemoryInput
from core.schemas.orchestrator import (
    AgentHealthStatus,
    AgentName,
    AgentTask,
    CrossAgentMessage,
    IntentType,
    MasterOrchestratorInput,
    MasterOrchestratorOutput,
    QAValidationOutput,
    SystemHealthMonitor,
    TaskDecomposition,
)

logger = get_logger(__name__)

_INTENT_KEYWORDS: dict[IntentType, tuple[str, ...]] = {
    IntentType.COVER_LETTER_TASK: ("cover letter", "coverletter", "personalize letter"),
    IntentType.JOB_APPLICATION_AUTOMATION: ("apply", "application", "auto apply", "submit"),
    IntentType.WEB_SCRAPING: ("scrape", "search jobs", "find jobs", "job search"),
    IntentType.WORKFLOW_TRIGGER: ("n8n", "workflow", "trigger", "automate pipeline"),
}


class MasterOrchestrator:
    """
    Coordinates BrowserAutomation + CoverLetter + n8n + Memory agents.

    Execution order (always):
      1. Browser automation (data gathering)
      2. Cover letter (personalization)
      3. n8n workflow trigger
      4. Memory + self-improvement
    """

    def __init__(self, agent_registry: dict | None = None) -> None:
        from agents import get_agent_registry

        self._registry = agent_registry or get_agent_registry()
        self._qa = SystemValidationAgent()
        self._health = SystemHealthMonitor()

    def classify_intent(self, request: str) -> IntentType:
        text = request.lower()
        hits = {intent: sum(1 for kw in keywords if kw in text) for intent, keywords in _INTENT_KEYWORDS.items()}

        if "search" in text and "job" in text:
            hits[IntentType.WEB_SCRAPING] = hits.get(IntentType.WEB_SCRAPING, 0) + 1

        matched = [intent for intent, count in hits.items() if count > 0]

        if len(matched) > 1:
            return IntentType.MIXED_PIPELINE
        if len(matched) == 1:
            return matched[0]
        if any(word in text for word in ("resume", "ats")):
            return IntentType.MIXED_PIPELINE
        return IntentType.WEB_SCRAPING

    def decompose_tasks(self, intent: IntentType, payload: MasterOrchestratorInput) -> TaskDecomposition:
        tasks: list[AgentTask] = []

        if intent in {
            IntentType.WEB_SCRAPING,
            IntentType.JOB_APPLICATION_AUTOMATION,
            IntentType.MIXED_PIPELINE,
        }:
            tasks.append(AgentTask(agent=AgentName.BROWSER_AUTOMATION, action="scrape_jobs"))

        if intent in {
            IntentType.COVER_LETTER_TASK,
            IntentType.JOB_APPLICATION_AUTOMATION,
            IntentType.MIXED_PIPELINE,
        }:
            tasks.append(AgentTask(agent=AgentName.COVER_LETTER, action="generate_cover_letter"))

        if intent == IntentType.WORKFLOW_TRIGGER or (
            payload.trigger_n8n
            and intent in {IntentType.MIXED_PIPELINE, IntentType.JOB_APPLICATION_AUTOMATION, IntentType.WEB_SCRAPING}
        ):
            tasks.append(AgentTask(agent=AgentName.N8N, action="trigger_workflow"))

        tasks.append(AgentTask(agent=AgentName.MEMORY, action="store_and_reflect"))
        return TaskDecomposition(intent=intent, tasks=tasks)

    def validate_system(self, *, require_n8n: bool = False, n8n_available: bool = True) -> QAValidationOutput:
        return self._qa.validate(
            agent_registry=self._registry,
            require_n8n=require_n8n,
            n8n_available=n8n_available,
        )

    async def execute(self, payload: MasterOrchestratorInput) -> MasterOrchestratorOutput:
        intent = self.classify_intent(payload.request)
        plan = self.decompose_tasks(intent, payload)
        ctx = AgentContext(user_id=payload.user_id, correlation_id=str(uuid4()))

        qa = self.validate_system(
            require_n8n=any(t.agent == AgentName.N8N for t in plan.tasks),
            n8n_available=await self._check_n8n_health(),
        )
        if qa.test_status == "FAIL":
            self._health.n8n = AgentHealthStatus.FAILED if "n8n" in str(qa.issues_found) else self._health.n8n
            return MasterOrchestratorOutput(
                status="failed",
                intent=intent,
                results={"qa": qa.model_dump()},
                system_health="red",
                task_plan=plan,
                improvement_insights=qa.recommendations,
            )

        results: dict[str, Any] = {}
        messages: list[CrossAgentMessage] = []
        workflows_triggered: list[str] = []
        generated_documents: list[str] = []
        memory_updates: list[str] = []
        improvement_insights: list[str] = []

        job_data: dict[str, Any] = {}
        cover_letter_data: dict[str, Any] = {}

        for task in plan.tasks:
            try:
                if task.agent == AgentName.BROWSER_AUTOMATION:
                    job_data = await self._run_browser_agent(payload, ctx)
                    results["browser"] = job_data
                    messages.append(
                        CrossAgentMessage.model_validate(
                            {"from": task.agent.value, "to": AgentName.COVER_LETTER.value, "data": job_data}
                        )
                    )

                elif task.agent == AgentName.COVER_LETTER:
                    cover_letter_data = await self._run_cover_letter_agent(payload, ctx, job_data)
                    results["cover_letter"] = cover_letter_data
                    if cover_letter_data.get("cover_letter_id"):
                        generated_documents.append(cover_letter_data["cover_letter_id"])
                    messages.append(
                        CrossAgentMessage.model_validate(
                            {
                                "from": task.agent.value,
                                "to": AgentName.N8N.value,
                                "data": {**job_data, **cover_letter_data},
                            }
                        )
                    )

                elif task.agent == AgentName.N8N:
                    workflow_result = await self._trigger_n8n(payload, {**job_data, **cover_letter_data})
                    results["n8n"] = workflow_result
                    if workflow_result.get("triggered"):
                        workflows_triggered.append(payload.n8n_workflow)
                    messages.append(
                        CrossAgentMessage.model_validate(
                            {"from": task.agent.value, "to": AgentName.MEMORY.value, "data": workflow_result}
                        )
                    )

                elif task.agent == AgentName.MEMORY:
                    memory_result = await self._run_memory_agent(payload, ctx, results)
                    results["memory"] = memory_result.model_dump()
                    memory_updates.append("workflow_outcome_stored")

                    brain = await observe_and_learn(
                        user_id=payload.user_id,
                        workflow_result={
                            "workflow": plan.intent.value,
                            "result": "completed",
                            "output": results,
                        },
                        context=ctx,
                    )
                    results["self_improvement"] = brain.model_dump()
                    improvement_insights.extend(brain.improvement_plan.agents.get("browser", []))
                    improvement_insights.extend(brain.reflection.insights)

            except Exception as exc:
                logger.error("master_orchestrator_task_failed", agent=task.agent.value, error=str(exc))
                self._mark_agent_failed(task.agent)
                brain = await observe_and_learn(
                    user_id=payload.user_id,
                    failure_report={
                        "component": task.agent.value,
                        "reason": str(exc),
                        "impact": "pipeline_step_failed",
                        "fix_suggestion": f"Retry {task.action} with validated input",
                    },
                    context=ctx,
                )
                return MasterOrchestratorOutput(
                    status="failed",
                    intent=intent,
                    results=results,
                    workflows_triggered=workflows_triggered,
                    generated_documents=generated_documents,
                    memory_updates=memory_updates,
                    system_health=self._health.overall,
                    task_plan=plan,
                    cross_agent_messages=messages,
                    improvement_insights=brain.reflection.insights,
                )

        return MasterOrchestratorOutput(
            status="completed",
            intent=intent,
            results=results,
            workflows_triggered=workflows_triggered,
            generated_documents=generated_documents,
            memory_updates=memory_updates,
            system_health=self._health.overall,
            task_plan=plan,
            cross_agent_messages=messages,
            improvement_insights=improvement_insights,
        )

    async def _run_browser_agent(self, payload: MasterOrchestratorInput, ctx: AgentContext) -> dict[str, Any]:
        agent = self._registry["job_search"]()
        search_input = JobSearchInput(
            keywords=payload.keywords or ["software engineer"],
            location=payload.location,
            use_mock_connectors=payload.use_mock_connectors,
            limit=10,
        )
        output = await agent.run(search_input, ctx)
        ranked_jobs = sorted(output.jobs, key=lambda j: j.title)
        top_job = ranked_jobs[0] if ranked_jobs else None
        return {
            "jobs_found": output.count,
            "top_job": top_job.model_dump() if top_job else {},
            "job_id": payload.job_id or (output.job_ids[0] if output.job_ids else ""),
        }

    async def _run_cover_letter_agent(
        self,
        payload: MasterOrchestratorInput,
        ctx: AgentContext,
        job_data: dict[str, Any],
    ) -> dict[str, Any]:
        agent = self._registry["cover_letter"]()
        job_id = payload.job_id or job_data.get("job_id") or "unknown-job"
        output = await agent.run(CoverLetterInput(user_id=payload.user_id, job_id=job_id), ctx)
        return output.model_dump()

    async def _run_memory_agent(self, payload: MasterOrchestratorInput, ctx: AgentContext, results: dict):
        agent = self._registry["memory"]()
        return await agent.run(MemoryInput(user_id=payload.user_id, query=str(results)), ctx)

    async def _trigger_n8n(self, payload: MasterOrchestratorInput, data: dict[str, Any]) -> dict[str, Any]:
        settings = get_settings()
        webhook = getattr(settings, "n8n_webhook_url", None) or "http://localhost:5678/webhook"
        url = f"{webhook.rstrip('/')}/{payload.n8n_workflow}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(url, json={"user_id": payload.user_id, "payload": data})
                triggered = response.status_code < 400
                if not triggered:
                    self._health.n8n = AgentHealthStatus.DEGRADED
                return {"triggered": triggered, "status_code": response.status_code, "workflow": payload.n8n_workflow}
        except httpx.HTTPError:
            self._health.n8n = AgentHealthStatus.DEGRADED
            return {"triggered": False, "status_code": 0, "workflow": payload.n8n_workflow, "skipped": True}

    async def _check_n8n_health(self) -> bool:
        settings = get_settings()
        webhook = getattr(settings, "n8n_webhook_url", None)
        if not webhook:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                await client.get(webhook.rsplit("/", 1)[0])
            return True
        except httpx.HTTPError:
            return False

    def _mark_agent_failed(self, agent: AgentName) -> None:
        if agent == AgentName.BROWSER_AUTOMATION:
            self._health.browser_agent = AgentHealthStatus.FAILED
        elif agent == AgentName.COVER_LETTER:
            self._health.cover_letter_agent = AgentHealthStatus.FAILED
        elif agent == AgentName.N8N:
            self._health.n8n = AgentHealthStatus.FAILED
        elif agent == AgentName.MEMORY:
            self._health.memory_agent = AgentHealthStatus.FAILED
