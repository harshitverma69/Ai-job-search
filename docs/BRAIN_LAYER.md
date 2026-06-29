# Brain Layer — Memory + Reflection + Self-Improvement Agent

> **Canonical document** for the system's learning engine.  
> **Last updated:** 2026-06-30  
> **Implementation:** `agents/self-improvement-agent/`  
> **Registry key:** `self_improvement`

---

## Role

The brain layer is **not a database**. It is the long-term intelligence layer that:

- Remembers user behavior and preferences
- Learns from past actions and workflow outcomes
- Reflects on success, failure, and partial success
- Emits improvement plans for all downstream agents
- Evolves system behavior over time

It **does not execute tasks directly** (no job apply, no cover letter generation). It observes, stores, reflects, and improves.

---

## Position in the system

```mermaid
flowchart TB
    subgraph Execution Agents
        CL[Cover Letter Agent]
        BA[Browser Automation]
        N8N[n8n Workflows]
        JS[Job Search Agent]
        RES[Resume Agent]
    end

    subgraph Brain Layer
        SI[Self-Improvement Agent]
        MM[MemoryManager]
        RE[ReflectionEngine]
        IP[ImprovementPlanner]
    end

    CL -->|outcomes| SI
    BA -->|failures| SI
    N8N -->|workflow results| SI
    JS -->|interaction logs| SI
    RES -->|ATS results| SI

    SI --> MM
    SI --> RE
    SI --> IP

    IP -->|suggestions| CL
    IP -->|suggestions| BA
    IP -->|suggestions| N8N
    IP -->|suggestions| JS
    IP -->|suggestions| RES
```

**Related docs:** [AGENT_ARCHITECTURE.md](./AGENT_ARCHITECTURE.md) · [MEMORY_OPTIMIZATION.md](./MEMORY_OPTIMIZATION.md) · [MASTER_PROJECT_PLAN.md](./MASTER_PROJECT_PLAN.md)

---

## Input types

The brain layer accepts four observation types:

| Input | Fields | Example |
|-------|--------|---------|
| **Interaction log** | `user_request`, `agent_response`, `execution_result`, `agent_name` | User asked for remote jobs; agent returned 12 results; `partial_success` |
| **Workflow result** | `workflow`, `result`, `issues`, `output` | `job_application_pipeline` failed at LinkedIn login |
| **User feedback** | `message`, `sentiment`, `category` | "Too generic — apply only remote backend roles" |
| **Failure report** | `component`, `reason`, `impact`, `fix_suggestion` | Browser selector mismatch on Naukri portal |

---

## Memory types (structured)

Only **long-term meaningful** information is stored. Temporary chat data is discarded.

### 1. User profile memory

Stable preferences inferred from feedback and behavior.

```json
{
  "type": "user_profile",
  "preferences": {
    "job_roles": ["Backend Engineer"],
    "location_preference": "Remote",
    "salary_expectation": "12-20 LPA",
    "tone": "confident",
    "avoid": ["startup intern roles"]
  }
}
```

### 2. Skill memory

Skills inferred from resume content and interaction corpus.

```json
{
  "type": "skill_memory",
  "skills": ["Java", "Spring Boot", "System Design"],
  "confidence": 0.87
}
```

### 3. Behavior memory

How the user interacts with the system.

```json
{
  "type": "behavior_memory",
  "pattern": "prefers concise outputs",
  "observation": "user frequently rejects long explanations"
}
```

### 4. Workflow memory

Automation pipeline outcomes.

```json
{
  "type": "workflow_memory",
  "workflow": "job_application_pipeline",
  "result": "partial_success",
  "issues": ["linkedin login failed", "captcha blocked automation"]
}
```

### 5. Failure memory (critical)

Repeated failures are counted and surfaced as patterns.

```json
{
  "type": "failure_memory",
  "component": "browser_automation",
  "reason": "selector mismatch on job portal",
  "impact": "failed job extraction",
  "fix_suggestion": "use adaptive DOM selector strategy",
  "occurrence_count": 3
}
```

**Schema source:** `core/schemas/memory_types.py`  
**Storage engine:** `agents/self-improvement-agent/engine/memory_manager.py` (`StructuredMemoryStore`)

---

## Memory rules

| Rule | Behavior |
|------|----------|
| Store only long-term info | No ephemeral chat turns |
| Merge duplicates | User profile and failures merge by stable key |
| Update outdated preferences | New feedback overrides old preference fields |
| Never overwrite without reason | Version increments on update |
| Flag repeated failures | `occurrence_count >= 2` triggers pattern insights |

---

## Reflection engine (4 steps)

After every observation, the brain layer analyzes:

| Step | Question | Output |
|------|----------|--------|
| 1 | What happened? | `success` / `failure` / `partial_success` |
| 2 | Why did it happen? | User input, system limit, browser failure, n8n issue |
| 3 | What pattern is emerging? | Repeated failures, user preferences, bottlenecks |
| 4 | What should be improved? | Actionable items per downstream agent |

**Implementation:** `agents/self-improvement-agent/engine/reflection_engine.py`

---

## Self-improvement targets

Improvement suggestions are generated for:

| Agent | Example suggestions |
|-------|----------------------|
| **Cover Letter Agent** | Tone defaults, ATS keyword density, company personalization |
| **Browser Automation** | Fallback selectors, session persistence, CAPTCHA → manual approval |
| **n8n Workflows** | Retry nodes, dead-letter queues, auth failure routing |
| **Job Search Agent** | Remote-first filters, negative role filters, rate-limit staggering |
| **Resume Agent** | Keyword promotion from verified skills only |

**Implementation:** `agents/self-improvement-agent/engine/improvement_planner.py`

---

## Output format (strict JSON)

Every brain layer invocation returns three blocks:

### 1. Memory update

```json
{
  "status": "memory_updated",
  "new_memories": [],
  "updated_memories": []
}
```

### 2. Reflection

```json
{
  "status": "reflected",
  "summary": "Job application workflow partially succeeded due to login failure",
  "insights": [
    "LinkedIn login frequently blocks automation",
    "User prefers remote backend roles"
  ]
}
```

### 3. Improvement plan

```json
{
  "status": "improvement_plan",
  "agents": {
    "browser_automation": [
      "Add fallback selector strategy",
      "Introduce session persistence layer"
    ],
    "n8n": [
      "Add retry node for failed submissions"
    ],
    "cover_letter_agent": [
      "Increase ATS keyword density accuracy"
    ]
  }
}
```

**Pydantic models:** `SelfImprovementOutput` in `core/schemas/agent_io.py`

---

## Usage

### Direct agent invocation

```python
from core.base_agent import AgentContext
from core.schemas import (
    FailureReportInput,
    SelfImprovementInput,
    WorkflowResultInput,
)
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

print(output.reflection.summary)
print(output.improvement_plan.agents)
```

### Post-task observer (recommended)

```python
from core.orchestration.brain_observer import observe_and_learn

result = await observe_and_learn(
    user_id="user-1",
    workflow_result={
        "workflow": "job_application_pipeline",
        "result": "partial_success",
        "issues": ["captcha blocked automation"],
    },
    user_feedback={
        "message": "cover letter was too generic",
        "sentiment": "negative",
        "category": "correction",
    },
)
```

### Wire after n8n / browser automation

Call `observe_and_learn()` at the end of:

- `n8n/workflows/03-auto-apply-approval.json` (HTTP node → brain endpoint)
- `backend/app/automation/auto_apply.py` (after Playwright run)
- Any agent's `reflect()` hook via workflow engine

---

## Relationship to other memory components

| Component | Role | Scope |
|-----------|------|-------|
| **Self-Improvement Agent** | Learning engine — patterns, preferences, cross-agent optimization | Structured typed memory |
| **Memory Agent** | Recall/store agent outputs for generation context | PostgreSQL + Qdrant |
| **Reflection Agent** | Resume-focused post-task reports | ATS improvement loop |
| **OptimizedMemoryService** | Disk + MongoDB + Qdrant persistence | Resume versions, archives |
| **MemoryIntegration** | Pre/post execution hooks on all BaseAgents | Top-k lazy load |

The brain layer **complements** — does not replace — the existing memory stack.

---

## Tests

```bash
pytest tests/unit/test_self_improvement_agent.py -v
```

Covers: workflow + failure storage, user preference learning, repeated failure counting, n8n/browser improvement routing.

---

## Configuration

Uses the same memory stack as the rest of the platform. See [MEMORY_OPTIMIZATION.md](./MEMORY_OPTIMIZATION.md):

```env
MEMORY_TOP_K=5
MAX_ACTIVE_CONTEXT_CHARS=8000
MEMORY_ARCHIVE_DIR=storage/archives
REFLECTION_COMPRESS_AFTER_COUNT=10
```

---

## Changelog

| Date | Change |
|------|--------|
| 2026-06-30 | Brain layer implemented: `SelfImprovementAgent`, structured memory types, reflection engine, improvement planner, `brain_observer` helper |
