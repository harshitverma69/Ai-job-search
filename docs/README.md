# AI Career OS — Documentation Index

> **Start here.** This index links every maintained document.  
> **Last updated:** 2026-06-30

---

## Primary document (everything in one place)

| Document | Purpose | When to read |
|----------|---------|--------------|
| **[PROJECT_STATUS.md](./PROJECT_STATUS.md)** | **Done vs remaining** — what's built, what's partial, what's left | Status check, sprint planning, stakeholder updates |
| **[PRODUCTION_DEPENDENCIES.md](./PRODUCTION_DEPENDENCIES.md)** | **External deps checklist** — infra, keys, services needed before prod | Pre-deployment collection, DevOps setup |
| **[MASTER_PROJECT_PLAN.md](./MASTER_PROJECT_PLAN.md)** | Living master plan — vision, architecture, feature status, sprint log, risks, roadmap | First read for any contributor; update after every sprint |
| **[BRAIN_LAYER.md](./BRAIN_LAYER.md)** | Memory + Reflection + Self-Improvement Agent — system prompt, memory types, reflection engine, improvement plans | Brain layer design, learning behavior, cross-agent optimization |

---

## Architecture

| Document | Purpose |
|----------|---------|
| [architecture/OVERVIEW.md](./architecture/OVERVIEW.md) | Enterprise layer diagram, event bus, migration map |
| [architecture/ENGINEERING_STANDARDS.md](./architecture/ENGINEERING_STANDARDS.md) | Mandatory coding and layering rules |
| [AGENT_ARCHITECTURE.md](./AGENT_ARCHITECTURE.md) | All agents, orchestration, improvement loops, API endpoints |
| [MEMORY_OPTIMIZATION.md](./MEMORY_OPTIMIZATION.md) | MongoDB + Qdrant + disk storage, lazy top-k, compression |
| [ER_DIAGRAM.md](./ER_DIAGRAM.md) | Database entity relationships |

---

## Operations

| Document | Purpose |
|----------|---------|
| [DEPLOYMENT.md](./DEPLOYMENT.md) | Docker, n8n, production setup |
| [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md) | Pre-launch verification |
| [API.md](./API.md) | REST API reference |
| [api/README.md](./api/README.md) | API module notes |

---

## Onboarding

| Document | Purpose |
|----------|---------|
| [onboarding/GETTING_STARTED.md](./onboarding/GETTING_STARTED.md) | Local dev setup |
| [onboarding/README.md](./onboarding/README.md) | Onboarding index |

---

## Decisions (ADRs)

| Document | Purpose |
|----------|---------|
| [decisions/README.md](./decisions/README.md) | ADR index |
| [decisions/001-monorepo-structure.md](./decisions/001-monorepo-structure.md) | Monorepo structure decision |

---

## Agent-specific docs

Each agent folder has its own README. See [agents/README.md](../agents/README.md) for the full catalog.

| Agent | Doc |
|-------|-----|
| Self-Improvement (Brain Layer) | [agents/self-improvement-agent/README.md](../agents/self-improvement-agent/README.md) |
| Memory | [agents/memory-agent/README.md](../agents/memory-agent/README.md) |
| Reflection | [agents/reflection-agent/README.md](../agents/reflection-agent/README.md) |
| Job Search | [agents/job-search-agent/README.md](../agents/job-search-agent/README.md) |
| Resume | [agents/resume-agent/README.md](../agents/resume-agent/README.md) |
| ATS | [agents/ats-agent/README.md](../agents/ats-agent/README.md) |
| Cover Letter | [agents/cover-letter-agent/README.md](../agents/cover-letter-agent/README.md) |
| Apply | [agents/apply-agent/README.md](../agents/apply-agent/README.md) |

---

## Core modules

| Module | Doc |
|--------|-----|
| Memory integration | [core/memory/README.md](../core/memory/README.md) |
| Base agent | [core/base_agent/README.md](../core/base_agent/README.md) |
| Schemas | [core/schemas/README.md](../core/schemas/README.md) |
| Events | [core/events/README.md](../core/events/README.md) |

---

## Infrastructure

| Module | Doc |
|--------|-----|
| Infrastructure overview | [infrastructure/README.md](../infrastructure/README.md) |
| n8n workflows | [infrastructure/n8n/README.md](../infrastructure/n8n/README.md) |
| Docker | [infrastructure/docker/README.md](../infrastructure/docker/README.md) |
| MongoDB | [infrastructure/mongodb/README.md](../infrastructure/mongodb/README.md) |
| Qdrant | [infrastructure/qdrant/README.md](../infrastructure/qdrant/README.md) |

---

## Documentation maintenance rules

1. **Single source of truth**
   - Project-wide status → `PROJECT_STATUS.md` (done vs remaining)
   - Vision + roadmap → `MASTER_PROJECT_PLAN.md`
   - Brain layer spec + behavior → `BRAIN_LAYER.md`
   - Agent list + orchestration → `AGENT_ARCHITECTURE.md`

2. **After every implementation sprint**
   - Update feature status in `MASTER_PROJECT_PLAN.md`
   - Append sprint log entry with date and outcome
   - Update agent README if behavior changed
   - Add cross-links in this index if a new doc is created

3. **Do not duplicate**
   - Agent implementation details live in `agents/<name>/README.md`
   - Architecture diagrams live in `AGENT_ARCHITECTURE.md` or `architecture/OVERVIEW.md`
   - API contracts live in `API.md` and `contracts/`

4. **Keep dates current**
   - Every top-level doc should have a **Last updated** line when materially changed

5. **Never delete future ideas**
   - Deprecate with strikethrough in `MASTER_PROJECT_PLAN.md` only
