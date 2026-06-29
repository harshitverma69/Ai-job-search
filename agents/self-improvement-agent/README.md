# Self-Improvement Agent (Brain Layer)

Long-term intelligence layer for the AI job search system. This agent **does not execute tasks** — it observes, stores, reflects, and improves system behavior over time.

## Responsibilities

- Store structured memory: user profile, skills, behavior, workflow outcomes, failures
- Reflect on success / failure / partial success after every observation
- Detect recurring patterns and user preference signals
- Emit improvement plans for Cover Letter, Browser Automation, n8n, Job Search, and Resume agents

## Input Types

| Input | Purpose |
|-------|---------|
| `interaction_log` | User request + agent response + execution result |
| `workflow_result` | Automation pipeline outcome and issues |
| `user_feedback` | Explicit corrections and style preferences |
| `failure_report` | Component failures with fix suggestions |

## Output Format (strict JSON)

```json
{
  "memory_update": { "status": "memory_updated", "new_memories": [], "updated_memories": [] },
  "reflection": { "status": "reflected", "summary": "...", "insights": [] },
  "improvement_plan": { "status": "improvement_plan", "agents": { "browser_automation": [] } }
}
```

## Dependencies

- `agents/base-agent`
- `core/schemas/memory_types`
- `core/memory/integration` (persistence hook via BaseAgent)

## Usage

```python
from core.base_agent import AgentContext
from core.schemas import SelfImprovementInput, WorkflowResultInput, FailureReportInput
from agents.self_improvement_agent import SelfImprovementAgent

agent = SelfImprovementAgent()
output = await agent.run(
    SelfImprovementInput(
        user_id="user-1",
        workflow_result=WorkflowResultInput(
            workflow="job_application_pipeline",
            result="partial_success",
            issues=["linkedin login failed", "captcha blocked automation"],
        ),
        failure_report=FailureReportInput(
            component="browser_automation",
            reason="selector mismatch on job portal",
            impact="failed job extraction",
            fix_suggestion="use adaptive DOM selector strategy",
        ),
    ),
    AgentContext(user_id="user-1"),
)
```
