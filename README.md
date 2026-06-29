# AI Career OS — Enterprise Monorepo

> Autonomous, self-improving AI Career Operating System

## Monorepo Structure

```
ai-career-os/
├── apps/
│   ├── api/          # FastAPI gateway
│   └── web/          # Next.js frontend
├── services/         # Independent microservices (controller → service → repository → db)
├── agents/           # BaseAgent extensions (kebab-case folders)
├── core/             # Shared utilities, config, logger, events
├── infrastructure/   # db, mongodb, qdrant, redis, docker, n8n
├── contracts/        # ONLY shared communication layer (api, events, agents)
├── tests/
├── docs/
├── scripts/
├── backend/          # LEGACY — full business logic (migration in progress)
└── frontend/         # LEGACY — dashboard UI
```

## Quick Start

```bash
pip install -e ".[dev]"
pytest tests/ -v
docker compose up -d          # enterprise stack (see infrastructure/docker/)
uvicorn apps.api.main:app --reload
```

## Engineering Rules

- **Contract-first**: define schemas in `contracts/` before implementation
- **No cross-service imports** — communicate via events and contracts only
- **Layered services**: controller → service → repository → db
- **Agents** extend `BaseAgent`, orchestrate services, never access DB directly
- See [docs/architecture/ENGINEERING_STANDARDS.md](docs/architecture/ENGINEERING_STANDARDS.md)

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/README.md](docs/README.md) | **Documentation index — start here** |
| [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) | **Done vs remaining — status tracker** |
| [docs/PRODUCTION_DEPENDENCIES.md](docs/PRODUCTION_DEPENDENCIES.md) | **External dependencies for production** |
| [docs/MASTER_PROJECT_PLAN.md](docs/MASTER_PROJECT_PLAN.md) | Living master plan (vision, status, roadmap) |
| [docs/BRAIN_LAYER.md](docs/BRAIN_LAYER.md) | Memory + Reflection + Self-Improvement Agent |
| [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md) | All agents and orchestration |

## Legacy

The `backend/` and `frontend/` directories contain the original full implementation.
Migration to the enterprise structure is in progress — do not add new logic there.
