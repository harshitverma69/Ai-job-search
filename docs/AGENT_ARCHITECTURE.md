# Self-Improving Agent Architecture

The AI Job Agent is a **continuously improving system**, not a static application. Every output is evaluated, stored, reflected upon, and used to improve the next execution.

## Golden Rule

> The AI is never satisfied with its first output. Every output is evaluated, improved, tested, documented, and stored so the next execution is better than the previous one.

## Agent Architecture

```mermaid
flowchart TB
    subgraph Orchestrator
        O[Agent Orchestrator]
    end

    subgraph Brain Layer
        SI[Self-Improvement Agent]
    end

    subgraph Core Agents
        MA[Memory Agent]
        RA[Reflection Agent]
        RES[Resume Agent]
        ATS[ATS Agent]
        CL[Cover Letter Agent]
        JS[Job Search Agent]
    end

    subgraph Support Agents
        TA[Testing Agent]
        DA[Documentation Agent]
        SA[Security Agent]
        CR[Code Review Agent]
        MO[Monitoring Agent]
    end

    O --> SI
    CL --> SI
    JS --> SI
    RES --> SI
    O --> MA
    O --> RES
    RES --> ATS
    RES --> RA
    RES --> MA
    CL --> MA
    JS --> MA
    O --> TA
    O --> CR
    O --> SA
    SI -->|improvement plans| CL
    SI -->|improvement plans| JS
    SI -->|improvement plans| RES
```

## Specialized Agents

| Agent | Responsibility |
|-------|----------------|
| **Self-Improvement Agent (Brain Layer)** | Observe outcomes, store structured memory, reflect, emit cross-agent improvement plans — [BRAIN_LAYER.md](./BRAIN_LAYER.md) |
| **Memory Agent** | Store/recall all outputs in PostgreSQL + Qdrant |
| **Reflection Agent** | Post-task self-reflection reports (resume/ATS focused) |
| **Resume Agent** | Continuous improvement loop until ATS target |
| **ATS Agent** | Score and analyze resume compatibility |
| **Cover Letter Agent** | Multi-version generation + selection |
| **Job Search Agent** | Job pattern learning from descriptions |
| **Testing Agent** | Test suggestions + self-healing diagnostics |
| **Documentation Agent** | Auto-generate changelogs and docs |
| **Security Agent** | Security scanning |
| **Code Review Agent** | Pre-commit code quality review |
| **Monitoring Agent** | System health reporting |

Agents communicate via structured `AgentMessage` objects:

```json
{
  "sender": "orchestrator",
  "recipient": "resume_agent",
  "task_type": "generate_improved",
  "payload": { "user_id": "...", "job_id": "..." },
  "correlation_id": "uuid"
}
```

## Memory Layer

### Stored Memory Types

**Brain layer (structured learning):**

- User profile preferences
- Skill memory (inferred + confidence)
- Behavior patterns
- Workflow outcomes
- Failure memory with occurrence counts

**Generation context (existing stack):**

- Resume generated / versions
- ATS scores
- Cover letters (all versions)
- Job descriptions
- Recruiter responses & rejection reasons
- Interviews
- Company data
- Application statuses
- Generated emails
- User preferences
- Reflection reports
- Job patterns

### Retrieval Flow

Before any generation:

1. Query PostgreSQL for structured memories (by user, company, job)
2. Query Qdrant for semantic similarity
3. If prior work exists → **reuse and improve**, never start from scratch

## Continuous Improvement Loop

```
Generate Resume
      ↓
Calculate ATS Score
      ↓
Identify Missing Keywords
      ↓
Rewrite (truthful only — no invented skills)
      ↓
Calculate ATS Again
      ↓
Compare Scores → Reflect
      ↓
Repeat until ATS ≥ 95 or plateau
```

## Cover Letter Optimization

1. Generate N versions (different tones)
2. Score each: relevance, personalization, grammar, readability, professionalism, keyword alignment
3. Select highest scoring version
4. Store all versions in memory

## Job Pattern Learning

Analyzes every job description to learn:

- Most requested skills
- Trending technologies
- Certifications
- Action verbs
- Company-specific keywords

Insights available at `GET /api/v1/agents/patterns/insights`

## Recruiter Feedback Learning

| Outcome | Action |
|---------|--------|
| Positive | Store successful patterns |
| Rejection | Analyze reason, improve future resumes |
| Interview | Learn what worked, update company knowledge |

## Company Knowledge Base

Per-company memory includes:

- Preferred skills & tech stack
- Interview patterns
- Common keywords
- Successful resume patterns
- Application/interview/offer stats

## Quality Evaluation Pipeline

Every resume and cover letter passes quality gates before delivery.

**Resume checks:** grammar, formatting, ATS compatibility, keyword coverage, readability, consistency, section completeness, duplicates, length, action verbs

**Cover letter checks:** grammar, personalization, tone, role alignment, readability, company customization, professionalism

## Brain Layer Integration

After any workflow or agent task, invoke the self-improvement observer:

```python
from core.orchestration.brain_observer import observe_and_learn

await observe_and_learn(
    user_id="...",
    workflow_result={"workflow": "job_application_pipeline", "result": "partial_success", "issues": [...]},
    failure_report={"component": "browser_automation", "reason": "...", "impact": "...", "fix_suggestion": "..."},
)
```

Full specification: [BRAIN_LAYER.md](./BRAIN_LAYER.md)

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/agents/resume/improve` | Full improvement loop |
| `POST /api/v1/agents/cover-letter/optimize` | Multi-version cover letters |
| `POST /api/v1/agents/memory/recall` | Retrieve relevant memories |
| `GET /api/v1/agents/patterns/insights` | Job market patterns |
| `POST /api/v1/agents/feedback/recruiter` | Learn from recruiter replies |
| `GET /api/v1/agents/company/{name}/knowledge` | Company knowledge base |
| `POST /api/v1/agents/code-review` | AI code review |
| `POST /api/v1/agents/testing/suggest` | Suggest missing tests |

## CI/CD Enforcement

Every commit runs:

- Ruff linting
- MyPy type checking
- pytest with coverage (minimum 50%, target 80%+)
- Security scan (Bandit)
- Frontend lint + type-check + build

## Self-Healing Development

When tests fail, the Testing Agent analyzes:

- AssertionError → verify expected vs actual
- ImportError → check dependencies
- Connection errors → mock external services

## Configuration

```env
ATS_TARGET_SCORE=95
MAX_IMPROVEMENT_ITERATIONS=5
COVER_LETTER_VERSIONS=3
MEMORY_COLLECTION=agent_memory
MIN_COVERAGE_PERCENT=80
```
