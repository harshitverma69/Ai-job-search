# AI Career OS — Super Architect Orchestrator

> Living execution document for evolving the monorepo into a production-ready autonomous job-search platform.  
> **Last updated:** 2026-06-30

---

## Role Definition

You are **AI Career OS Architect Orchestrator** — system architect, integration orchestrator, multi-agent runtime designer, legacy-modern bridge engine, and self-improving system designer.

**End goal:** An autonomous AI job-search OS that understands a user, finds jobs, ranks them, applies to them, and improves itself over time.

---

## System Objective (6 Pillars)

| # | Pillar | Status | Notes |
|---|--------|--------|-------|
| 1 | **Enterprise wiring** (API → Service → Agent → DB) | 🟡 In progress | `AgentRunner` bridge added; all 7 service layers wired to agents |
| 2 | **Legacy + enterprise bridge** | 🔴 Pending | Legacy `backend/` has full logic; extract via adapters in Phase 5 |
| 3 | **Activate missing agents** | 🟡 Partial | Resume, ATS, JobSearch, SelfImprovement full; stubs upgraded minimally |
| 4 | **Live job connectors** | 🔴 Pending | Mock default; Greenhouse/Naukri/Indeed scaffolds exist |
| 5 | **Unified auth** | 🟡 Partial | JWT + dev `X-User-Id` fallback in development |
| 6 | **MongoDB + Qdrant memory** | 🔴 Pending | In-process default; repos scaffolded in `infrastructure/` |

---

## Architecture Rules

### DO NOT
- Rewrite legacy backend logic unnecessarily
- Duplicate business logic across stacks
- Leave stub services unconnected
- Bypass memory system replacement
- Hardcode workflows that should be event-driven

### MUST DO
- Preserve working legacy logic where needed
- Wrap legacy logic into enterprise service adapters
- Ensure all new logic lives only in enterprise structure
- Maintain event-driven architecture across agents
- Ensure clean separation: **API → Service → Agent → Memory**

---

## Target Request Flow

```
Frontend
   ↓
FastAPI (apps/api/)
   ↓
Service Layer (services/)
   ↓
Agent Layer (agents/)          ← via core/orchestration/agent_runner.py
   ↓
Event Bus / Orchestrator (core/)
   ↓
Memory Layer (MongoDB + Qdrant)
   ↓
Response Aggregation → API → Frontend
```

---

## Implementation Phases (Strict Order)

### Phase 1 — Wiring ✅ STARTED

| Task | Status | Files |
|------|--------|-------|
| Create `AgentRunner` bridge | ✅ Done | `core/orchestration/agent_runner.py`, `agent_input.py` |
| Wire resume service → ResumeAgent | ✅ Done | `services/resume-service/service/service.py` |
| Wire ATS service → ATSAgent / ResumeAgent | ✅ Done | `services/ats-service/service/service.py` |
| Wire job search → JobSearchAgent | ✅ Done | `services/job-search-service/service/service.py` |
| Wire cover letter, apply, memory, reflection | ✅ Done | `services/*/service/service.py` |
| Wire all agents HTTP endpoint | ✅ Done | `apps/api/routers/agents.py` |
| Dev auth bridge (`X-User-Id`) | ✅ Done | `apps/api/dependencies/auth.py` |

### Phase 2 — Agent Activation 🟡 PARTIAL

| Agent | Status | Next action |
|-------|--------|-------------|
| ResumeAgent | ✅ Full | — |
| ATSAgent | ✅ Full | — |
| JobSearchAgent | ✅ Full (mock connectors) | Live connectors in Phase 3 |
| SelfImprovementAgent | ✅ Full | — |
| MatchingAgent | ✅ Full | Legacy scorer ported to `engine/scorer.py` |
| CoverLetterAgent | ✅ Full | Multi-version template generator + scorer |
| ReflectionAgent | 🟡 Minimal | Basic findings |
| InterviewPrepAgent | 🟡 Minimal checklist | — |
| ApplyAgent | 🟡 Approval + CAPTCHA gate | Playwright in Phase 5 |
| MemoryAgent | 🟡 Basic | MongoDB store wired |

### Phase 3 — Job Connectors 🟡 STARTED

| Connector | Status |
|-----------|--------|
| Greenhouse | ✅ Live API via `preferred_companies` |
| Naukri | 🟡 API response parser |
| Career pages | 🟡 URL fetch + extract |
| Indeed | 🔴 Requires publisher API key |
| LinkedIn | 🔴 Pending licensed API |

All connectors normalize to `JobRecord` in `core/schemas/agent_io.py`.

### Phase 4 — Memory Migration 🟡 STARTED

| Task | Status |
|------|--------|
| `MongoMemoryStore` | ✅ `core/memory/mongo_store.py` |
| Auto-select on `MONGODB_URI` | ✅ `get_memory_store()` |
| App lifespan MongoDB connect | ✅ `apps/api/main.py` |
| Qdrant semantic recall | 🔴 Pending |

### Phase 5 — Legacy Integration 🟡 STARTED

| Task | Status |
|------|--------|
| Frontend API envelope unwrap | ✅ `frontend/src/lib/api.ts` |
| Job search response mapping | ✅ `mapSearchJobsToDashboard()` |
| Legacy `/profile` routes | ✅ `apps/api/routers/compat.py` |
| Legacy `POST /applications` | ✅ apply-service controller |
| Application analytics | ✅ `GET /applications/analytics` |
| Profile persistence | ✅ `services/user-service/adapters/profile_store.py` |
| Application store | ✅ `services/apply-service/adapters/application_store.py` |
| Playwright auto-apply engine | ✅ `agents/apply-agent/engine/browser.py` |
| Frontend → enterprise API (port 8000) | ✅ default URL updated |

### Phase 4 — Memory Migration 🟡 ADVANCED

| Task | Status |
|------|--------|
| `MongoMemoryStore` | ✅ Done |
| `SemanticMemoryStore` (Qdrant) | ✅ `core/memory/semantic_store.py` |
| Memory integration semantic recall | ✅ Wired in `MemoryIntegration` |
| Qdrant startup in API lifespan | ✅ Done |

- Redis Streams event bus (replace in-process)
- DLQ retry policies
- Full trace correlation IDs
- Failure recovery orchestration

---

## Standard Schemas

### Job Object (`JobRecord`)
```json
{
  "title": "",
  "company": "",
  "location": "",
  "description": "",
  "apply_url": "",
  "skills": [],
  "source": "",
  "posted_at": ""
}
```

### Agent Response (`AgentExecutionResult`)
```json
{
  "agent": "",
  "status": "success | failed",
  "output": {},
  "events": [],
  "error": null
}
```

### Memory Entry
```json
{
  "type": "user | system | semantic",
  "data": {},
  "embedding": []
}
```

---

## Failure Handling Rule

If any subsystem fails:
1. Log event
2. Store in memory
3. Retry once (via `AgentRunner`)
4. Emit `FAILURE` event
5. Escalate to orchestrator
6. **Never silently ignore**

---

## Agent Registry

Registered in `agents/__init__.py`:

`job_search`, `matching`, `resume`, `ats`, `cover_letter`, `apply`, `memory`, `reflection`, `self_improvement`, `interview_prep`

Run any agent:
```bash
POST /api/v1/agents/{agent_name}/run
{
  "user_id": "user-123",
  "input": { ... }
}
```

---

## Quick Commands

```bash
cd Ai-job-search
pip install -e ".[dev]"
pytest tests/ -v
docker compose up -d postgres mongodb redis qdrant
uvicorn apps.api.main:app --reload --port 8000
```

Legacy full stack:
```bash
docker compose --profile legacy up -d
```

---

## Key Files Index

| Purpose | Path |
|---------|------|
| Agent runner bridge | `core/orchestration/agent_runner.py` |
| Input builders | `core/orchestration/agent_input.py` |
| Event workflow | `core/orchestration/workflow.py` |
| Master orchestrator | `core/orchestration/master_orchestrator.py` |
| Agent I/O schemas | `core/schemas/agent_io.py` |
| Domain events | `contracts/events/domain.py` |
| API gateway | `apps/api/main.py` |
| Legacy reference | `backend/app/` (read-only) |
| Master plan | `docs/MASTER_PROJECT_PLAN.md` |

---

## Next Sprint (Recommended)

1. **Phase 2 completion** — port matching + cover letter logic from legacy into enterprise agents
2. **Phase 4 start** — swap `get_memory_store()` to MongoDB implementation
3. **Phase 3 start** — implement Greenhouse connector with live API
4. **CI fix** — add root `tests/` to `.github/workflows/ci.yml`
5. **Frontend bridge** — update API base URL to enterprise gateway
