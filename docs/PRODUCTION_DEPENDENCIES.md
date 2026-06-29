# Production Dependencies — External Requirements Checklist

> **Purpose:** Everything required **outside the repo** before AI Career OS can run in production.  
> **Last updated:** 2026-06-30  
> **Related:** [PROJECT_STATUS.md](./PROJECT_STATUS.md) · [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md) · [DEPLOYMENT.md](./DEPLOYMENT.md)

Use this as a collection checklist — gather keys, provision infra, and wire integrations before deployment.

**Legend:** ✅ in repo (config/Docker) · 🟡 partial/stub · ❌ missing externally

---

## Summary

| Category | Items |
|----------|-------|
| Infrastructure | 13 |
| Secrets & API keys | 25+ |
| External services | 20+ |
| AI/ML dependencies | 9 |
| DevOps requirements | 16 |
| Critical gaps | 24 |

---

## 1. Infrastructure Requirements

| # | Component | Purpose | Repo state | Production need |
|---|-----------|---------|------------|-----------------|
| 1 | **PostgreSQL 16+** | Users, profiles, jobs, applications, outreach | ✅ Docker Compose | Managed cluster, backups, PgBouncer, replication |
| 2 | **MongoDB 7+** | Memory metadata, brain-layer indexes, reflection summaries | ✅ Docker Compose | Atlas or replica set; **required** — in-process fallback loses data on restart |
| 3 | **Qdrant 1.12+** | Job + memory embeddings, semantic search | ✅ Docker Compose | Qdrant Cloud or persistent self-hosted + backup |
| 4 | **Redis 7+** | Cache, sessions, future queues | ✅ Docker Compose | HA + persistence if used for queues |
| 5 | **Persistent disk / block storage** | Resume PDFs, reflection archives | 🟡 `storage/archives` | Mounted volume or replace with object storage |
| 6 | **Object storage** | Resume/cover-letter artifacts | ❌ Supabase env only | S3 / Supabase / GCS bucket |
| 7 | **n8n instance** | 5 workflow automations | ✅ Docker Compose | Self-hosted or n8n Cloud + persistent volume |
| 8 | **Playwright browser runtime** | Headless auto-apply | 🟡 in code | Dedicated worker image with browser binaries |
| 9 | **Background workers** | Long-running job search, apply, embed | ❌ | Celery / Redis Queue / Arq |
| 10 | **Message queue / event backbone** | Multi-instance event delivery | ❌ in-process bus only | Kafka / RabbitMQ / Redis Streams |
| 11 | **Reverse proxy + TLS** | HTTPS, routing | ❌ | Nginx / Caddy / Traefik / cloud LB |
| 12 | **DNS + domains** | api.*, app.*, n8n.* | ❌ | Production domains |
| 13 | **Search index (optional)** | Full-text job search at scale | ❌ | Elasticsearch / OpenSearch |

### Required environment variables (infra)

```env
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
DATABASE_SYNC_URL=postgresql://user:pass@host:5432/db
MONGODB_URI=mongodb+srv://user:pass@cluster/db
REDIS_URL=redis://:password@host:6379/0
QDRANT_URL=https://qdrant.example.com
QDRANT_COLLECTION=job_embeddings
QDRANT_EMBEDDINGS_COLLECTION=memory_embeddings
MEMORY_ARCHIVE_DIR=/data/archives
```

---

## 2. Secrets & API Keys Required

### Authentication & security

| Secret | Required for | Status |
|--------|--------------|--------|
| `APP_SECRET_KEY` | FastAPI signing | 🟡 default `change-me` — **rotate** |
| `ENCRYPTION_KEY` | Sensitive field encryption | 🟡 placeholder — **rotate** |
| `CLERK_SECRET_KEY` | Production JWT auth | ❌ not wired |
| `CLERK_PUBLISHABLE_KEY` | Frontend auth widget | ❌ |
| Google OAuth client ID/secret | Optional social login | ❌ not in repo |

### Databases & cache

| Secret | Required for |
|--------|--------------|
| `DATABASE_URL` | PostgreSQL async connection |
| `DATABASE_SYNC_URL` | Migrations (Alembic) |
| `MONGODB_URI` | Memory metadata persistence |
| `REDIS_URL` | Cache / future queues |
| `QDRANT_URL` + `QDRANT_API_KEY` | Vector DB (Cloud) |

### AI providers

| Secret | Required for |
|--------|--------------|
| `OPENAI_API_KEY` | LLM + `text-embedding-3-small` (1536-dim) |
| `OPENAI_MODEL` | e.g. `gpt-4o-mini` |
| `GEMINI_API_KEY` | Alternate LLM + embeddings |
| `GEMINI_MODEL` | e.g. `gemini-2.0-flash` |
| `AI_DEFAULT_PROVIDER` | `openai` or `gemini` |

### Observability

| Secret | Required for |
|--------|--------------|
| `LANGFUSE_PUBLIC_KEY` | LLM tracing |
| `LANGFUSE_SECRET_KEY` | LLM tracing |
| `LANGFUSE_HOST` | Langfuse endpoint |

### Automation & integrations

| Secret | Required for |
|--------|--------------|
| `N8N_WEBHOOK_URL` | Workflow triggers |
| `N8N_ENCRYPTION_KEY` | n8n credential encryption |
| `N8N_BASIC_AUTH_USER/PASSWORD` | Protect n8n admin UI |
| `INDEED_PUBLISHER` | Indeed job ads API — **empty without this** |
| `SMTP_HOST/PORT/USER/PASS` | n8n email notifications |
| `SENDGRID_API_KEY` or AWS SES | Transactional email (recommended) |
| `SUPABASE_URL` + `SUPABASE_KEY` | Planned resume storage |
| `CORS_ORIGINS` | Production frontend domain(s) |

### Job platforms (optional / high friction)

| Secret | Platform | Status |
|--------|----------|--------|
| `LINKEDIN_CLIENT_ID/SECRET/TOKEN` | LinkedIn Jobs API | ❌ skeleton returns empty |
| Naukri session/API | Naukri scraping | 🟡 public endpoint, ToS risk |
| Greenhouse board slug | Public board API | ✅ no key — needs company slug |
| Platform login vault | Auto-apply sessions | ❌ not built — encrypt if added |

---

## 3. External Services & Integrations

| Service | Role | Wired in repo? |
|---------|------|--------------|
| **Clerk** | User authentication | 🟡 config only |
| **OpenAI API** | Resume, cover letter, embeddings | 🟡 mock without key |
| **Google Gemini API** | Alternate LLM | 🟡 mock without key |
| **Langfuse** | AI observability | 🟡 optional |
| **n8n** | Cron, webhooks, email | ✅ Docker + 5 workflows |
| **Indeed Publisher API** | Job search | 🟡 needs `INDEED_PUBLISHER` |
| **Greenhouse Public API** | Job search | ✅ public boards |
| **Lever / Ashby APIs** | Job search | 🟡 scaffolds |
| **Naukri jobapi** | Job search | 🟡 ToS/rate-limit risk |
| **LinkedIn Jobs API** | Job search | ❌ empty skeleton |
| **Wellfound** | Job search | 🟡 scaffold |
| **Playwright** | Browser auto-apply | 🟡 dry-run without install |
| **Browserless / Playwright grid** | Scaled browsers | ❌ optional |
| **Proxy provider** (Bright Data, etc.) | Scraping safety | ❌ not integrated |
| **SendGrid / SES / Postmark** | Email | ❌ n8n uses placeholder SMTP |
| **Supabase** | File storage | ❌ env only |
| **CAPTCHA solving** | — | ❌ **not used by design** — manual approval only |
| **Twilio / WhatsApp** | Notifications | ❌ not in codebase |

---

## 4. AI / ML Dependencies

| Component | Provider | Notes |
|-----------|----------|-------|
| Primary LLM | OpenAI **or** Gemini | Required for real resume/cover letter text in legacy backend |
| Embeddings (legacy) | OpenAI `text-embedding-3-small` | 1536-dim → Qdrant |
| Embeddings (Gemini) | `text-embedding-004` | 768-dim |
| Embeddings (enterprise agents) | Local hash-based (32-dim) | No external API; lower semantic quality |
| Vector DB | Qdrant | Must match embedding dimensions on re-index |
| Reranking model | — | ❌ not used |
| External resume parser | — | ❌ not used (internal heuristics) |
| Langfuse | External SaaS | AI ops / cost tracking |

**Production recommendation:** Pick one LLM provider, one embedding model, re-index Qdrant after any model change.

---

## 5. DevOps / Deployment Requirements

| Item | Status | Action |
|------|--------|--------|
| Docker + Docker Compose | ✅ | Use for staging; extend for prod |
| Container registry (GHCR/ECR) | ❌ | Push api/web/worker images |
| GitHub Actions CI | ✅ | Lint, test, build, Bandit |
| CD pipeline | ❌ | Deploy on merge to staging/prod |
| Kubernetes (optional) | ❌ | Scale API + Playwright workers |
| Secrets vault (Vault/Doppler/AWS SM) | ❌ | Replace plain `.env` |
| Env tiers (dev/staging/prod) | 🟡 | Separate DB + keys per tier |
| TLS certificates | ❌ | Let's Encrypt / cloud-managed |
| Centralized logging (ELK/Loki/Datadog) | ❌ | Aggregate API + n8n + workers |
| Metrics / APM | ❌ | Prometheus, Datadog |
| Error tracking (Sentry) | ❌ | |
| Alembic migrations on deploy | 🟡 | Scaffold exists; not enforced |
| DB backup automation | ❌ | Postgres PITR, MongoDB, Qdrant snapshots |
| Image vulnerability scanning | ❌ | Trivy/Snyk in CI |
| Health checks + autoscaling | 🟡 partial | LB probes + HPA needed |

---

## 6. Data Flow Dependencies

### Job ingestion pipeline

**Must exist externally:**
- PostgreSQL (persist jobs)
- At least one live job source (Greenhouse slug, Indeed Publisher, etc.)
- n8n scheduled trigger → API
- Optional: Qdrant + OpenAI for embeddings

**Breaks without:** Live connector credentials → mock/empty job feed.

### Resume generation pipeline

**Must exist externally:**
- PostgreSQL (user profile)
- OpenAI or Gemini API key
- Disk volume or object storage for PDF/DOCX

**Breaks without:** LLM key → mock AI text.

### Application automation pipeline

**Must exist externally:**
- Playwright on worker
- Reachable apply URLs
- User approval (`AUTO_APPLY_REQUIRE_APPROVAL=true`)
- n8n approval webhook (workflow 03)

**Breaks without:** Playwright browsers → dry-run only; CAPTCHA → manual pause (by design).

### Memory persistence pipeline

**Must exist externally:**
- `MONGODB_URI` (metadata)
- `QDRANT_URL` (semantic recall)
- Persistent `MEMORY_ARCHIVE_DIR`

**Breaks without:** MongoDB → in-process RAM, data lost on restart.

### Brain layer pipeline

**Must exist externally:**
- Explicit `observe_and_learn()` calls after workflows
- Future: MongoDB persistence for brain memory types

**Breaks without:** Invocation — learning does not auto-run; restart loses in-process brain state.

### n8n orchestration

**Must exist externally:**
- Running n8n with workflows imported
- API reachable from n8n container
- Production hostnames (not `backend:8000`)
- SMTP for email workflow

### Frontend

**Must exist externally:**
- `NEXT_PUBLIC_API_URL` → production API
- Clerk keys on frontend
- `CORS_ORIGINS` includes app domain

---

## 7. Critical Gaps (Stub vs Production)

### Currently stubbed in repo

| Gap | Impact |
|-----|--------|
| MockJobConnector default | Fake/empty jobs in dev |
| LinkedIn connector | Always returns empty |
| Indeed connector | Empty without `INDEED_PUBLISHER` |
| Clerk auth | Dev `X-User-Id` header only |
| InMemoryMemoryStore default | Memory lost on restart |
| Brain layer in-process store | Learning lost on restart |
| In-process EventBus | Breaks with multiple API instances |
| Enterprise agent stubs | Cover letter, matching, apply, etc. minimal |
| Supabase storage | Env vars only |
| n8n hardcoded `backend:8000` + demo user UUID | Wrong in production |
| Playwright generic selectors | Not production-ready per platform |
| Embedding dimension split (32 vs 1536) | Poor/failed semantic search if mixed |

### Missing externally (will break production)

| Missing | Consequence |
|---------|-------------|
| `OPENAI_API_KEY` or `GEMINI_API_KEY` | Mock AI output |
| `MONGODB_URI` | Memory lost every restart |
| Persistent volume for archives | PDFs lost on container recycle |
| Playwright in worker image | Auto-apply never submits |
| n8n SMTP + production URLs | No scheduled automation or emails |
| Clerk or equivalent auth | No secure multi-user access |
| Background workers | API timeouts under load |
| TLS + reverse proxy | Insecure webhooks and OAuth |
| Secrets vault | Key leakage risk from `.env` |

### Legal / operational risks

- **Naukri / LinkedIn / Indeed scraping** — ToS violations possible; use official APIs or licensed feeds.
- **CAPTCHA / MFA** — automation pauses correctly; never deploy bypass services.
- **Platform credential storage** — if added, must use encrypted vault, never plain text.

---

## 8. Pre-deployment collection checklist

Copy and track:

```
INFRA
[ ] PostgreSQL provisioned + backups
[ ] MongoDB Atlas / cluster provisioned
[ ] Qdrant Cloud / self-hosted provisioned
[ ] Redis provisioned
[ ] Persistent disk or S3 for archives
[ ] n8n deployed + workflows imported
[ ] Playwright worker image built
[ ] Reverse proxy + TLS configured
[ ] DNS records set

SECRETS
[ ] APP_SECRET_KEY rotated
[ ] ENCRYPTION_KEY rotated
[ ] DATABASE_URL set
[ ] MONGODB_URI set
[ ] REDIS_URL set
[ ] QDRANT_URL (+ API key if cloud)
[ ] OPENAI_API_KEY or GEMINI_API_KEY set
[ ] CLERK keys set (frontend + backend)
[ ] LANGFUSE keys set
[ ] INDEED_PUBLISHER set (if using Indeed)
[ ] SMTP / SendGrid configured in n8n
[ ] CORS_ORIGINS set for production domain

INTEGRATIONS
[ ] At least 2 live job connectors tested
[ ] LLM generation tested end-to-end
[ ] n8n scheduled search firing
[ ] Email notification test sent
[ ] Auto-apply dry-run + approval flow tested
[ ] Health endpoints monitored

COMPLIANCE
[ ] Job platform ToS reviewed
[ ] Privacy policy published
[ ] User consent for automated applications
[ ] GDPR/data retention policy defined
```

---

## Machine-readable summary (JSON)

```json
{
  "infrastructure": [
    "PostgreSQL 16+ cluster",
    "MongoDB 7+ cluster",
    "Qdrant 1.12+ vector DB",
    "Redis 7+ cache/queues",
    "Persistent disk or object storage",
    "n8n instance",
    "Playwright browser workers",
    "Background worker pool (Celery/RQ)",
    "Message queue (Kafka/RabbitMQ/Redis Streams)",
    "Reverse proxy + TLS",
    "DNS domains",
    "Object storage (S3/Supabase)"
  ],
  "secrets_required": [
    "APP_SECRET_KEY",
    "ENCRYPTION_KEY",
    "DATABASE_URL",
    "MONGODB_URI",
    "REDIS_URL",
    "QDRANT_URL",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "CLERK_SECRET_KEY",
    "CLERK_PUBLISHABLE_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "N8N_WEBHOOK_URL",
    "INDEED_PUBLISHER",
    "SMTP credentials",
    "SENDGRID_API_KEY or AWS SES",
    "CORS_ORIGINS"
  ],
  "external_services": [
    "Clerk",
    "OpenAI or Gemini",
    "Langfuse",
    "n8n",
    "Indeed Publisher API",
    "Greenhouse Public API",
    "SendGrid/SES",
    "Playwright/Browserless",
    "Proxy provider (optional)"
  ],
  "ai_ml_dependencies": [
    "OpenAI gpt-4o-mini or Gemini flash",
    "OpenAI text-embedding-3-small or Gemini text-embedding-004",
    "Qdrant for vector storage"
  ],
  "devops_requirements": [
    "Docker",
    "GitHub Actions CI",
    "CD pipeline",
    "Secrets vault",
    "TLS certificates",
    "Centralized logging",
    "Metrics/APM",
    "DB backups"
  ],
  "critical_gaps": [
    "Mock job connectors by default",
    "Clerk not wired",
    "In-memory memory fallback",
    "No background workers",
    "No production SMTP",
    "Playwright dry-run without browsers",
    "n8n hardcoded dev URLs"
  ]
}
```

---

## How to update this document

After provisioning external services or closing gaps:

1. Update checklist boxes and status columns
2. Add new secrets/services as integrations are wired
3. Move items from **Critical Gaps** to **Done** in [PROJECT_STATUS.md](./PROJECT_STATUS.md)
4. Update **Last updated** date above
