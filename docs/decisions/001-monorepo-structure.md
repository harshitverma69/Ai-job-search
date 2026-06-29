# ADR-001: Enterprise Monorepo Structure

**Status:** Accepted  
**Date:** 2026-06-30

## Context

AI Career OS evolved from a flat `backend/` + `frontend/` layout. Enterprise requirements demand DDD, event-driven agents, and clear layer separation.

## Decision

Adopt monorepo structure:

```
apps/       → deployable applications (api, web)
agents/     → autonomous agents (BaseAgent)
services/   → domain service ports
core/       → shared kernel
infra/      → infrastructure
tests/      → unit / integration / e2e
docs/       → architecture, ADRs, API
```

## Consequences

- Legacy `backend/` and `frontend/` retained during migration
- New development targets `apps/`, `agents/`, `services/`, `core/`
- Python packages use underscores (not hyphens)
- Event bus starts in-process; Redis Streams for production

## Alternatives Considered

- Multi-repo microservices — rejected for MVP complexity
- Full rewrite deleting legacy — rejected; incremental migration preferred
