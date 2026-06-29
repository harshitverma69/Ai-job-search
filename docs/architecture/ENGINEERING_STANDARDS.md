# Engineering Standards — AI Career OS

## Architecture

Monorepo enterprise system. Modules are independent; no tight coupling.

```
Agent → Service → Repository → DB
        ↓
     Event Bus
        ↓
   Other Agents
```

## Import Rules

| Allowed | Forbidden |
|---------|-----------|
| `core/*` from anywhere | Cross-service imports |
| `contracts/*` from services, agents, apps | Circular imports |
| Service internal layers only within service | Agents accessing DB directly |

## Service Layers

Each service under `services/*-service/`:

1. **controller/** — HTTP only, no business logic
2. **service/** — business logic, calls repository
3. **repository/** — DB access only
4. **db/** — models, no business logic

## Agent Rules

Every agent in `agents/*-agent/`:

- Extends `BaseAgent` from `agents/base-agent/`
- Defines input/output via `contracts/agents/schemas.py`
- Emits uppercase domain events (`JOB_FOUND`, `RESUME_GENERATED`, …)
- Loads memory lazily via `load_memory()`
- Never accesses database without repository layer

## Event Naming

All events **UPPERCASE**: `JOB_RANKED`, `ATS_SCORED`, `MEMORY_UPDATED`, etc.

Canonical definitions: `contracts/events/domain.py`

## Error Format

```json
{
  "error": true,
  "code": "ATS_SCORE_FAILED",
  "message": "...",
  "details": {}
}
```

Use `core/exceptions/errors.py` — `CareerOSError.to_response()`.

## Logging Format

Structured JSON via `core/logger`:

```json
{
  "timestamp": "",
  "service": "",
  "level": "",
  "event": "",
  "message": "",
  "metadata": {}
}
```

## REST API

| Method | Path |
|--------|------|
| GET | `/jobs` |
| POST | `/jobs/search` |
| POST | `/resume/generate` |
| POST | `/ats/score` |
| POST | `/cover-letter/generate` |
| POST | `/apply/submit` |

Contracts: `contracts/api/routes.py`

## Testing

Every module requires unit, integration, and contract tests before feature completion.

## Configuration

- All config via environment variables
- `.env.example` at repo root
- Loader: `core/config`

## Docker

- Root `docker-compose.yml` — full stack
- Service definitions: `infrastructure/docker/`

## Development Checklist

1. Define contract in `contracts/`
2. Scaffold service layers (no business logic yet)
3. Wire agent to service via HTTP/events
4. Add tests
5. Update folder README.md
