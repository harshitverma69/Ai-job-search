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
| 1 | **Enterprise wiring** (API → Service → Agent → DB) | ✅ Done | All 7 services + 10 agents wired via `AgentRunner` |
| 2 | **Legacy + enterprise bridge** | 🟡 Advanced | Compat routes, frontend envelope, Playwright apply |
| 3 | **Activate missing agents** | 🟡 Advanced | Matching + cover letter full; apply/reflection/interview minimal |
| 4 | **Live job connectors** | 🟡 Partial | Greenhouse, Naukri, Indeed (publisher key), career pages |
| 5 | **Unified auth** | 🟡 Partial | JWT + dev `X-User-Id` fallback in development |
| 6 | **MongoDB + Qdrant memory** | 🟡 Advanced | Auto-select stores; semantic recall integrated |

---

## Architecture Rules

### DO NOT
- Rewrite legacy backend logic unnecessarily
- Duplicate business logic across stacks
- Leave stub services unconnected
- Bypass memory system replacement
- Hardcode workflows that should be event-driven
- Add new logic to `backend/` or `frontend/` legacy paths (read-only reference)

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

## Implementation Phases

### Phase 1 — Enterprise Wiring ✅ DONE

| Task | Status | Files |
|------|--------|-------|
| Create `AgentRunner` bridge | ✅ | `core/orchestration/agent_runner.py`, `agent_input.py` |
| Wire all 7 service layers | ✅ | `services/*/service/service.py` |
| Wire all agents HTTP endpoint | ✅ | `apps/api/routers/agents.py` |
| Dev auth bridge (`X-User-Id`) | ✅ | `apps/api/dependencies/auth.py` |

### Phase 2 — Agent Activation 🟡 ADVANCED

| Agent | Status | Notes |
|-------|--------|-------|
| ResumeAgent | ✅ Full | — |
| ATSAgent | ✅ Full | — |
| JobSearchAgent | ✅ Full | Mock + live connectors |
| SelfImprovementAgent | ✅ Full | — |
| MatchingAgent | ✅ Full | Weighted scorer in `engine/scorer.py` |
| CoverLetterAgent | ✅ Full | Template generator + multi-version scorer |
| ApplyAgent | 🟡 | Approval gates + Playwright browser engine |
| ReflectionAgent | 🟡 Minimal | Basic findings |
| InterviewPrepAgent | 🟡 Minimal | Checklist |
| MemoryAgent | 🟡 Basic | Delegates to memory integration |

### Phase 3 — Job Connectors 🟡 PARTIAL

| Connector | Status |
|-----------|--------|
| Greenhouse | ✅ Live API via `preferred_companies` |
| Naukri | 🟡 API response parser |
| Indeed | 🟡 Requires `INDEED_PUBLISHER` env var |
| Career pages | 🟡 URL fetch + extract |
| LinkedIn | 🔴 Licensed API only (skeleton) |

All connectors normalize to `JobRecord` in `core/schemas/agent_io.py`.

### Phase 4 — Memory Migration 🟡 ADVANCED

| Task | Status |
|------|--------|
| `MongoMemoryStore` | ✅ `core/memory/mongo_store.py` |
| Auto-select on `MONGODB_URI` | ✅ `get_memory_store()` |
| `SemanticMemoryStore` (Qdrant) | ✅ `core/memory/semantic_store.py` |
| Memory integration semantic recall | ✅ `core/memory/integration.py` |
| App lifespan MongoDB + Qdrant | ✅ `apps/api/main.py` |

### Phase 5 — Legacy Integration 🟡 ADVANCED

| Task | Status |
|------|--------|
| Frontend API envelope unwrap | ✅ `frontend/src/lib/api.ts` |
| Job search response mapping | ✅ `mapSearchJobsToDashboard()` |
| Legacy `/profile` routes | ✅ `apps/api/routers/compat.py` |
| Auto-apply + notifications | ✅ compat routes |
| Profile persistence | ✅ `services/user-service/adapters/profile_store.py` |
| Application store (Mongo fallback) | ✅ `services/apply-service/adapters/` |
| Playwright auto-apply engine | ✅ `agents/apply-agent/engine/browser.py` |
| Frontend → enterprise API (port 8000) | ✅ default URL updated |

### Phase 6 — Event System + n8n 🟡 ADVANCED

| Task | Status |
|------|--------|
| `HybridEventBus` Redis fan-out | ✅ `core/events/bus.py` |
| Redis pub/sub bridge + event log | ✅ `core/events/redis_bridge.py` |
| Redis consumer (subscribe side) | ✅ `core/events/redis_consumer.py` |
| API lifespan consumer startup | ✅ when `EVENT_BUS_REDIS_CONSUME=true` |
| n8n workflows → enterprise API | ✅ `n8n/workflows/01-05` |
| Events trace endpoint | ✅ `GET /api/v1/events` |
| n8n JWT auth | 🔴 Pending (uses demo `X-User-Id`) |
| SMTP daily email workflow | 🔴 Pending |

---

## Test Status

```bash
pytest tests/ -q   # 270+ passing, ~97% coverage
```

Key fixes applied:
- `BaseAgent.emit_event()` uses `get_event_bus()` (not cached instance) for test isolation
- Global conftest isolates `.env` MongoDB/Redis pollution
- Indeed connector tests clear `get_settings()` cache after env changes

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
cd frontend && npm run dev   # points to :8000
```

**Key env vars:**
```env
MONGODB_URI=mongodb://localhost:27017
EVENT_BUS_USE_REDIS=false
EVENT_BUS_REDIS_CONSUME=false   # true in Docker Compose
INDEED_PUBLISHER=               # optional
N8N_WEBHOOK_URL=http://localhost:5678/webhook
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
| Redis bridge + consumer | `core/events/redis_bridge.py`, `redis_consumer.py` |
| API gateway | `apps/api/main.py` |
| Legacy compat routes | `apps/api/routers/compat.py` |
| Frontend API client | `frontend/src/lib/api.ts` |
| n8n workflows | `n8n/workflows/` |
| Legacy reference | `backend/app/` (read-only) |

---

## Next Sprint (Recommended)

1. **n8n JWT auth** — replace hardcoded demo user UUID with signed tokens
2. **CI fix** — add root `tests/` to `.github/workflows/ci.yml`
3. **E2E smoke** — profile → search → match → resume → apply → track
4. **LLM cover letter adapter** — optional port from legacy `cover_letter_optimizer.py`
5. **Persistent MongoDB profiles** — replace in-process profile store
6. **LinkedIn connector** — licensed API integration when credentials available
