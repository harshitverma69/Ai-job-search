# AI Career OS — Project Status & External Requirements

> **Single source of truth** for what is built, what is left, and what you must provision outside the repo.  
> **Last updated:** 2026-06-30  
> **Repository:** [github.com/harshitverma69/Ai-job-search](https://github.com/harshitverma69/Ai-job-search)  
> **Related:** [MASTER_PROJECT_PLAN.md](./MASTER_PROJECT_PLAN.md) · [PRODUCTION_DEPENDENCIES.md](./PRODUCTION_DEPENDENCIES.md) · [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md)

**Legend:** ✅ Done · 🟡 Partial · ❌ Not started / blocked

---

## Quick summary

| Area | Status |
|------|--------|
| Monorepo + enterprise scaffold | ✅ Complete |
| Legacy backend (`backend/`) business logic | ✅ Full implementation |
| Enterprise agents + services | 🟡 Wired; some agents still minimal vs legacy |
| Legacy frontend (`frontend/`) | ✅ Dashboard UI builds and runs |
| Enterprise frontend (`apps/web/`) | 🟡 Scaffold only |
| Tests | ✅ **338 passing**, 1 skipped, **100% coverage** (core/agents/contracts/apps.api) |
| Docker + CI | ✅ Compose stack + GitHub Actions |
| GitHub | ✅ Pushed to `origin/main` |
| Production launch | ❌ Blocked on auth, live job data, prod infra keys, deployment hardening |

---

## ✅ DONE — Completed work

### Repository & architecture

| Item | Location / notes |
|------|------------------|
| Enterprise monorepo structure | `apps/`, `services/`, `agents/`, `core/`, `contracts/`, `infrastructure/`, `tests/`, `docs/` |
| Contract-first layer | `contracts/api`, `contracts/events`, `contracts/agents` |
| Engineering standards doc | `docs/architecture/ENGINEERING_STANDARDS.md` |
| Layered services (controller → service → repository → db) | 5 core + auth/user/memory/reflection services |
| BaseAgent framework | `agents/base-agent/` — validation, events, memory hooks, reflection |
| API gateway | `apps/api/` — health, events, agents, service routes, middleware |
| Docker Compose | Postgres, MongoDB, Redis, Qdrant, n8n, api, web (legacy profile optional) |
| CI/CD | GitHub Actions — lint, mypy, pytest, frontend build, Bandit |
| Documentation index | Master plan, brain layer, agent architecture, API, deployment, ER diagram |

### Legacy backend (`backend/`) — full product logic

| Feature | Status |
|---------|--------|
| User profiles, jobs, applications, outreach | ✅ |
| Resume builder + PDF/DOCX export | ✅ |
| ATS engine + improvement loop (target score 95) | ✅ |
| Cover letter optimizer (multi-version scoring) | ✅ |
| Job matching + skill gap analysis | ✅ |
| Interview prep, recruiter outreach templates | ✅ |
| Recruiter feedback learner + company knowledge base | ✅ |
| Optimized memory (MongoDB + disk + Qdrant, lazy top-k) | ✅ |
| Playwright auto-apply skeleton (approval gate, CAPTCHA detect) | ✅ |
| n8n workflows (5 exported) | ✅ |

### Enterprise agents (`agents/`)

| Agent | Status |
|-------|--------|
| Self-Improvement (Brain Layer) | ✅ Full — memory, reflection, improvement planner |
| Resume Agent | ✅ Full — generate, iterate, export |
| ATS Agent | ✅ Full — score, keywords, suggestions |
| Job Search Agent | ✅ Full — pipeline, 10 connectors (mock by default) |
| Cover Letter Agent | 🟡 Engine present; thinner than legacy optimizer |
| Apply Agent | 🟡 Browser engine + approval gate |
| Matching Agent | 🟡 Basic scoring |
| Memory / Reflection Agents | 🟡 Scaffold + wiring |
| Interview Prep Agent | 🟡 Minimal checklist |

### Enterprise services (`services/`)

| Service | Status |
|---------|--------|
| job-search-service | ✅ HTTP + service + repository layers |
| resume-service | ✅ |
| ats-service | ✅ |
| cover-letter-service | ✅ |
| apply-service | ✅ + Mongo application store adapter |
| auth-service | 🟡 Register/login scaffold |
| user-service | 🟡 Profile scaffold |
| memory-service | 🟡 |
| reflection-service | 🟡 |

### Frontend

| Item | Status |
|------|--------|
| Legacy Next.js dashboard (`frontend/`) | ✅ Landing, jobs, applications kanban, profile, settings |
| Enterprise web (`apps/web/`) | 🟡 Scaffold only |

### Testing & quality

| Item | Status |
|------|--------|
| Unit + integration + contract tests | ✅ 338 passing |
| Coverage (core, agents, contracts, apps.api) | ✅ 100% |
| Coverage guard script | ✅ `scripts/coverage_guard.py` |
| Redis event consumer tests | ✅ |

### Orchestration

| Item | Status |
|------|--------|
| AgentRunner + MasterOrchestrator | ✅ |
| Workflow engine + reflection loop | ✅ |
| Brain observer hook | ✅ |
| Service → agent wiring | ✅ |

---

## 🟡 PARTIAL — Started but incomplete

| Area | Done | Remaining |
|------|------|-----------|
| **Authentication** | JWT register/login scaffold, dev `X-User-Id` fallback | Clerk production auth, frontend login |
| **Job connectors** | 10 connector scaffolds (Greenhouse, Lever, Indeed, etc.) | Live API keys + real data (mock/default today) |
| **Auto-apply** | Playwright engine, approval gate | Per-platform form fill (Greenhouse, Lever, Ashby) |
| **Memory (enterprise)** | In-memory + legacy Mongo/Qdrant path | Full enterprise Mongo/Qdrant repos as default |
| **Event bus** | In-process + optional Redis publish/consume | Production Redis Streams / multi-instance |
| **Frontend ↔ agents** | Legacy pages exist | Wire all agent actions in UI |
| **Analytics** | Basic counts | Charts, trends (Recharts) |
| **Legacy → enterprise migration** | Both stacks coexist | Retire `backend/` after parity |

---

## ❌ REMAINING — Not done / production blockers

### P0 — MVP launch

| # | Task |
|---|------|
| 1 | **Clerk auth** — replace dev headers end-to-end |
| 2 | **≥2 live job connectors** (e.g. Greenhouse + Indeed Publisher) |
| 3 | **Surface agent APIs in frontend** (improve resume, cover letter, apply) |
| 4 | **End-to-end smoke test** — profile → search → resume → apply → track |
| 5 | **Production deployment** — TLS, secrets vault, managed DBs |
| 6 | **Migrate `apps/web`** or fully standardize on `frontend/` |

### P1 — Post-MVP

| # | Task |
|---|------|
| 1 | Alembic migrations enforced on deploy |
| 2 | Background workers (Celery/RQ) for long jobs |
| 3 | Real Playwright workers in production |
| 4 | Analytics dashboard charts |
| 5 | Frontend E2E (Playwright) |
| 6 | n8n production SMTP + webhook URLs |
| 7 | Wire brain observer into all n8n flows |

### P2 — Scale / enterprise

Multi-tenant RBAC, Kubernetes, SOC2 audit export, white-label API, admin panel.

### Production checklist

See [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md) — security, backups, monitoring, compliance (all unchecked until launch).

---

## External infrastructure required

Everything below must exist **outside the repo** (local Docker is fine for dev; managed services for prod).

### Core infrastructure (required)

| Component | Purpose | Dev (Docker) | Production |
|-----------|---------|--------------|------------|
| **PostgreSQL 16+** | Users, jobs, applications, profiles | ✅ `docker compose` | Managed cluster + backups + PgBouncer |
| **MongoDB 7+** | Memory metadata, brain indexes, reflection summaries | ✅ `docker compose` | **MongoDB Atlas** or replica set (required — without it, memory is lost on restart) |
| **Qdrant 1.12+** | Embeddings, semantic job/memory search | ✅ `docker compose` | Qdrant Cloud or persistent self-hosted + backup |
| **Redis 7+** | Cache, event bus (optional), future queues | ✅ `docker compose` | HA instance if used for events/queues |
| **Persistent disk** | Resume PDFs, reflection archives | `./storage` mount | EBS volume or object storage |
| **n8n** | Scheduled search, notifications, improvement loops | ✅ `docker compose` | n8n Cloud or self-hosted + volume |
| **Reverse proxy + TLS** | HTTPS | ❌ | Nginx / Caddy / cloud LB |
| **Playwright runtime** | Browser auto-apply | Local install | Dedicated worker container |

### Optional / recommended at scale

| Component | Purpose |
|-----------|---------|
| Object storage (S3 / Supabase / GCS) | Resume & cover letter artifacts |
| Message queue (Redis Streams / Kafka / RabbitMQ) | Multi-instance event delivery |
| Background workers (Celery / RQ / Arq) | Long-running search, apply, embed jobs |
| Elasticsearch / OpenSearch | Full-text job search at scale |
| Browserless / Playwright grid | Scaled headless browsers |
| Proxy provider (Bright Data, etc.) | Scraping safety (not integrated) |

---

## Environment variables & API keys

Copy `.env.example` → `.env` and fill in values. **Never commit `.env`.**

### App & security (required for production)

| Variable | Required | Description |
|----------|----------|-------------|
| `APP_SECRET_KEY` | ✅ Prod | FastAPI signing — **rotate from default `change-me`** |
| `APP_ENV` | Optional | `development` \| `staging` \| `production` |
| `CORS_ORIGINS` | ✅ Prod | Comma-separated frontend URLs |
| `CLERK_SECRET_KEY` | ✅ Prod | Backend JWT validation |
| `CLERK_PUBLISHABLE_KEY` | ✅ Prod | Frontend auth widget (`NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`) |
| `RATE_LIMIT_PER_MINUTE` | Optional | Default `60` |

### Databases & cache

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL async URL (`postgresql+asyncpg://...`) |
| `DATABASE_SYNC_URL` | Migrations | Sync URL for Alembic |
| `MONGODB_URI` | ✅ Prod | e.g. `mongodb+srv://user:pass@cluster/` or `mongodb://localhost:27017` |
| `MONGODB_DATABASE` | Optional | Default `ai_career_os_memory` / `jobagent_memory` |
| `REDIS_URL` | Optional | Default `redis://localhost:6379/0` |
| `QDRANT_URL` | ✅ Prod | Default `http://localhost:6333` |
| `QDRANT_COLLECTION` | Optional | Job embeddings collection |
| `QDRANT_EMBEDDINGS_COLLECTION` | Optional | Memory embeddings (`memory_embeddings`) |
| `QDRANT_API_KEY` | Cloud only | Qdrant Cloud authentication |
| `QDRANT_VECTOR_SIZE` | Optional | Default `1536` (must match embedding model) |

### AI providers (required for real LLM output)

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | One of | OpenAI LLM + embeddings |
| `OPENAI_MODEL` | Optional | e.g. `gpt-4o-mini` |
| `GEMINI_API_KEY` | One of | Google Gemini alternate |
| `GEMINI_MODEL` | Optional | e.g. `gemini-2.0-flash` |
| `AI_DEFAULT_PROVIDER` | Optional | `openai` or `gemini` |

> Without an LLM key, resume/cover letter generation falls back to mock/heuristic output.

### Memory & agent tuning

| Variable | Default | Description |
|----------|---------|-------------|
| `MEMORY_TOP_K` | `5` | Lazy memory recall limit |
| `MAX_ACTIVE_CONTEXT_CHARS` | `8000` | Max chars in active context |
| `MEMORY_ARCHIVE_DIR` | `storage/archives` | Disk archive path |
| `REFLECTION_COMPRESS_AFTER_COUNT` | `10` | Compress old reflections |
| `RESUME_ARCHIVE_KEEP_IN_MONGO` | `2` | Hot resume versions in Mongo |
| `ATS_TARGET_SCORE` | `95` | Improvement loop target |
| `MAX_IMPROVEMENT_ITERATIONS` | `5` | Max resume rewrite loops |
| `COVER_LETTER_VERSIONS` | `3` | Versions to generate |
| `MIN_COVERAGE_PERCENT` | `100` | Keyword coverage gate |

### Event bus & integrations

| Variable | Default | Description |
|----------|---------|-------------|
| `EVENT_BUS_USE_REDIS` | `false` | Publish events to Redis |
| `EVENT_BUS_REDIS_CONSUME` | `false` | Consume events from Redis |
| `N8N_WEBHOOK_URL` | `http://localhost:5678/webhook` | n8n trigger URL |
| `INDEED_PUBLISHER` | empty | **Indeed Publisher ID** — empty = no Indeed jobs |

### Observability (optional)

| Variable | Description |
|----------|-------------|
| `LANGFUSE_PUBLIC_KEY` | LLM tracing |
| `LANGFUSE_SECRET_KEY` | LLM tracing |
| `LANGFUSE_HOST` | Default `https://cloud.langfuse.com` |

### Frontend

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | API base URL (e.g. `http://localhost:8000`) |

### Job platform keys (optional — enable live data)

| Variable / config | Platform | Notes |
|-------------------|----------|-------|
| `INDEED_PUBLISHER` | Indeed | Official ads API |
| Greenhouse board slug | Greenhouse | Public API — no key, needs company slug |
| Lever / Ashby company slug | Lever, Ashby | Public board APIs |
| LinkedIn OAuth / token | LinkedIn Jobs | Not fully wired — skeleton returns empty |
| Naukri | Naukri | Public endpoint — **ToS / rate-limit risk** |

### Email & storage (not wired — needed for prod n8n)

| Variable | Purpose |
|----------|---------|
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS` | n8n email notifications |
| `SENDGRID_API_KEY` or AWS SES | Transactional email (recommended) |
| `SUPABASE_URL`, `SUPABASE_KEY` | Planned resume file storage |

### n8n admin (production)

| Variable | Purpose |
|----------|---------|
| `N8N_ENCRYPTION_KEY` | Encrypt stored credentials |
| `N8N_BASIC_AUTH_USER` / `N8N_BASIC_AUTH_PASSWORD` | Protect n8n UI |

---

## What breaks without external deps

| Missing | Consequence |
|---------|-------------|
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Mock AI text, no real resume/cover letter |
| `MONGODB_URI` | Memory lost on every API restart |
| `QDRANT_URL` (down) | Semantic recall degrades; keyword paths still work |
| `INDEED_PUBLISHER` + live connectors | Job feed is mock/empty |
| Playwright in worker | Auto-apply stays dry-run |
| Clerk keys | No secure multi-user auth in production |
| TLS + reverse proxy | Insecure webhooks and cookies |
| Persistent volume / S3 | PDFs/archives lost on container recycle |
| n8n SMTP | No email notifications from workflows |

---

## Success metrics — current vs target

| Metric | Target | Current |
|--------|--------|---------|
| Unit/integration tests | All passing | ✅ **338 passed**, 1 skipped |
| Coverage (core/agents/contracts/apps.api) | 80%+ | ✅ **100%** |
| ATS final score | ≥ 95 | Loop configured; depends on profile/job |
| Docker one-command start | Yes | ✅ `docker compose up -d` |
| CI on every PR | Yes | ✅ GitHub Actions |
| Live job connectors | ≥ 2 | ❌ Mock by default |
| Production auth | Clerk | ❌ Dev headers / JWT scaffold |
| Production checklist | Complete | ❌ See PRODUCTION_CHECKLIST.md |

---

## Recommended next steps

1. Provision **MongoDB Atlas** + set `MONGODB_URI`
2. Add **OpenAI or Gemini** API key
3. Wire **Clerk** on frontend + backend
4. Enable **Greenhouse** + **Indeed** live connectors
5. Run **E2E smoke test** on staging
6. Complete **PRODUCTION_CHECKLIST.md**
7. Deploy with **TLS**, secrets vault, and managed Postgres

---

## How to update this document

After each sprint:

1. Move completed items from Partial → Done
2. Refresh test count and coverage numbers (`pytest tests/ -q`)
3. Check off external infra as provisioned
4. Update **Last updated** date
5. Mirror major changes in [MASTER_PROJECT_PLAN.md](./MASTER_PROJECT_PLAN.md)

For the full external-deps deep dive (data flows, legal risks, JSON export), see [PRODUCTION_DEPENDENCIES.md](./PRODUCTION_DEPENDENCIES.md).
