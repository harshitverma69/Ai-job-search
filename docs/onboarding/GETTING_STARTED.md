# Getting Started — AI Career OS

## Prerequisites

- Python 3.12+
- Node.js 20+ (for `apps/web`)
- Docker & Docker Compose

## Setup

```bash
git clone https://github.com/harshitverma69/Ai-job-search.git
cd Ai-job-search
cp .env.example .env
pip install -e ".[dev]"
```

## Run Tests

```bash
pytest tests/ -v
```

## Start Infrastructure

```bash
docker compose up -d postgres mongodb redis qdrant
# Or full stack including API:
docker compose up -d
```

## Run API Gateway

```bash
uvicorn apps.api.main:app --reload --port 8000
open http://localhost:8000/docs
```

## Run Web (scaffold)

```bash
cd apps/web && npm install && npm run dev
```

## Project Layout

| Path | Role |
|------|------|
| `contracts/` | Shared schemas — define first |
| `services/*-service/` | Domain microservices |
| `agents/*-agent/` | Orchestration agents |
| `core/` | Config, logger, events, exceptions |
| `infrastructure/` | DB, Redis, Qdrant, Docker, n8n |
| `apps/api/` | FastAPI gateway |
| `apps/web/` | Next.js frontend |

## Next Steps

1. Read [ENGINEERING_STANDARDS.md](../architecture/ENGINEERING_STANDARDS.md)
2. Review contracts in `contracts/agents/schemas.py`
3. Implement business logic in service layers (not agents)
4. Legacy code in `backend/` — reference only during migration
