# Enterprise Architecture Overview

## AI Career OS — Distributed Agent System

```
┌─────────────────────────────────────────────────────────────────┐
│                        apps/web (Next.js)                        │
│  Dashboard · Job Feed · Resume Editor · Tracker · Analytics      │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST
┌────────────────────────────▼────────────────────────────────────┐
│                     apps/api (FastAPI)                           │
│  Health · Events · Agent Orchestration · Auth (pending)          │
└──────┬──────────────────┬──────────────────┬────────────────────┘
       │                  │                  │
┌──────▼──────┐   ┌───────▼───────┐   ┌──────▼──────────────────────┐
│  services/  │   │   agents/     │   │      core/                  │
│  Ports +    │   │  BaseAgent    │   │  events · memory · config   │
│  adapters   │   │  extensions   │   │  schemas · logger · utils   │
└─────────────┘   └───────┬───────┘   └─────────────────────────────┘
                          │
                    Event Bus (in-process → Redis Streams)
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                         infra/                                   │
│  db (Postgres) · MongoDB · Qdrant · docker · n8n                │
└─────────────────────────────────────────────────────────────────┘
```

## Layer Responsibilities

| Layer | Directory | Responsibility |
|-------|-----------|----------------|
| Frontend | `apps/web/` | User-facing dashboard (scaffold) |
| API | `apps/api/` | HTTP gateway, orchestration |
| Services | `services/*/` | Domain ports — job search, resume, ATS, apply |
| Agents | `agents/*/` | Autonomous agents extending `BaseAgent` |
| Core | `core/` | Shared kernel — events, memory, config |
| Infra | `infra/` | DB models, Docker, n8n, Qdrant |

## Event-Driven Communication

All agents emit domain events:

- `JOB_FOUND` · `JOB_MATCHED` · `RESUME_GENERATED` · `ATS_SCORED`
- `COVER_LETTER_CREATED` · `APPLICATION_SUBMITTED`
- `REJECTION_RECEIVED` · `INTERVIEW_SCHEDULED`

See `core/events/types.py`

## Memory Rules

1. Never load full memory into RAM
2. Top-K lazy loading only (`MEMORY_TOP_K`)
3. MongoDB for metadata, disk for blobs, Qdrant for embeddings
4. Compress and archive old reflections
5. Brain layer stores structured learning memory separately — see [BRAIN_LAYER.md](../BRAIN_LAYER.md)

## Migration from Legacy

| Legacy | Enterprise |
|--------|------------|
| `backend/app/` | `apps/api/` + `services/` + `agents/` |
| `frontend/` | `apps/web/` (scaffold) — use `frontend/` until migrated |
| `backend/app/agents/` | `agents/` (new BaseAgent framework) |

Legacy code remains functional during migration. See [MASTER_PROJECT_PLAN.md](../MASTER_PROJECT_PLAN.md).

## Directory Map (Prompt → Actual)

| Spec (hyphen) | Python package (underscore) |
|---------------|----------------------------|
| `job-search-agent/` | `agents/job_search_agent/` |
| `resume-agent/` | `agents/resume_agent/` |
| `ats-agent/` | `agents/ats_agent/` |

Python requires underscore module names.
