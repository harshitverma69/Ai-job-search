# AI Career OS — Master Project Plan

> **Living document.** Update after every implementation sprint.  
> **Last updated:** 2026-06-30  
> **Repository:** [Ai-job-search](https://github.com/harshitverma69/Ai-job-search)  
> **Codename:** AI Job Agent → **AI Career OS**

---

## Vision

Build the world's most intelligent **AI Career Operating System** — an autonomous career assistant that searches jobs across platforms, optimizes resumes for ATS, generates personalized documents, automates supported applications, learns from outcomes, and **continuously improves** over time.

This is not a static resume builder. It is a self-improving, memory-driven, multi-agent platform that behaves like an autonomous senior engineering + career coaching team.

---

## Primary Goal

Create a **production-grade AI platform** that automates the complete job application lifecycle while remaining truthful, secure, and extensible — from job discovery through interview preparation and recruiter follow-up.

---

## Long-Term Objectives

| # | Objective | Target State |
|---|-----------|--------------|
| 1 | Multi-platform job search | Live API connectors for all major platforms |
| 2 | AI resume generation | Tailored PDF/DOCX per job, truth-preserving |
| 3 | ATS optimization | Loop until ≥ 95 score without fabricating skills |
| 4 | Cover letter generation | Multi-version scoring, best selection |
| 5 | Job matching engine | Explainable weighted scores |
| 6 | Browser automation | Playwright auto-apply with approval gates |
| 7 | Application tracker | Full kanban + analytics dashboard |
| 8 | AI memory | Disk + MongoDB + Qdrant, lazy top-k loading |
| 9 | Reflection engine | Post-task self-analysis, compressed archives |
| 10 | Interview preparation | Company research, STAR, technical Q&A |
| 11 | Recruiter outreach | Cold email, LinkedIn, follow-up templates |
| 12 | Analytics dashboard | Pipeline metrics, trends, success rates |
| 13 | Self-improving AI | 12 specialized agents, improvement loops |
| 14 | Enterprise-ready architecture | Auth, audit, rate limits, multi-tenant ready |

---

## Success Metrics

| Metric | Target | Current |
|--------|--------|---------|
| ATS score (final resume) | ≥ 95 | Loop configured (`ATS_TARGET_SCORE=95`); depends on profile/job fit |
| Resume generation time | < 60s (configurable) | Not benchmarked yet |
| Test coverage | 100% line coverage | ~39 tests passing; coverage guard script exists; target not yet met |
| Critical security issues | 0 | Bandit scan in CI; Clerk not fully wired |
| Modular architecture | Repository + agent pattern | ✅ Implemented |
| Docker deployment | One-command start | ✅ `docker compose up -d` |
| CI/CD | Lint + test + build on every PR | ✅ GitHub Actions |
| Production readiness | Checklist complete | Partial — see [PRODUCTION_CHECKLIST.md](./PRODUCTION_CHECKLIST.md) |

---

## Architecture Overview

*(Keep updated as layers evolve.)*

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI CAREER OS — LAYERS                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────── FRONTEND ───────────────────┐
│  Next.js 14 · Tailwind · Shadcn-style UI        │
│  Landing · Dashboard · Jobs · Applications ·    │
│  Profile · Skills · Settings                    │
└───────────────────────┬─────────────────────────┘
                        │ REST
┌─────────────────── BACKEND ──────────────────────┐
│  FastAPI · Clean architecture · Repository pattern│
│  /api/v1/* · /api/v1/agents/*                   │
└───────┬───────────┬───────────┬─────────────────┘
        │           │           │
┌───────▼───┐ ┌─────▼─────┐ ┌──▼──────────────────┐
│ PostgreSQL│ │ MongoDB   │ │ Redis               │
│ Users     │ │ Memory    │ │ Cache / sessions    │
│ Jobs      │ │ metadata  │ │                     │
│ Apps      │ │ summaries │ │                     │
└───────────┘ └─────┬─────┘ └─────────────────────┘
                    │
              ┌─────▼─────┐     ┌─────────────────┐
              │ Disk      │     │ Qdrant (local)  │
              │ Archives  │     │ Embeddings only │
              │ resumes/  │     │                 │
              │ reflections│    │                 │
              └───────────┘     └─────────────────┘

┌─────────────────── AI LAYER ───────────────────┐
│  OpenAI / Gemini (pluggable) · Langfuse tracing │
│  Resume · Cover letter · Interview · Outreach   │
└───────────────────────┬─────────────────────────┘
                        │
┌─────────────────── AUTOMATION ─────────────────┐
│  n8n (5 workflows) · scheduled search · approval │
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── BROWSER LAYER ────────────────┐
│  Playwright · auto-fill · CAPTCHA pause · approval│
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── MEMORY LAYER ─────────────────┐
│  OptimizedMemoryService · top-k lazy load · eviction│
│  Reflection compression · version disk archive   │
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── BRAIN LAYER ──────────────────┐
│  Self-Improvement Agent · structured memory types  │
│  Reflection engine · cross-agent improvement plans│
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── AGENT LAYER ──────────────────┐
│  Orchestrator + 13 agents (Self-Improvement,      │
│  Memory, Reflection, Resume, ATS, Cover Letter…)  │
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── TESTING LAYER ────────────────┐
│  pytest · coverage_guard.py · CI enforcement     │
└───────────────────────┬──────────────────────────┘
                        │
┌─────────────────── DEPLOYMENT ───────────────────┐
│  Docker Compose · GitHub Actions · docs/           │
└────────────────────────────────────────────────────┘
```

**Key docs:** [PROJECT_STATUS.md](./PROJECT_STATUS.md) · [API.md](./API.md) · [AGENT_ARCHITECTURE.md](./AGENT_ARCHITECTURE.md) · [BRAIN_LAYER.md](./BRAIN_LAYER.md) · [MEMORY_OPTIMIZATION.md](./MEMORY_OPTIMIZATION.md) · [ER_DIAGRAM.md](./ER_DIAGRAM.md) · [DEPLOYMENT.md](./DEPLOYMENT.md)

---

## Planned Features

| Feature | Status | Priority | Notes |
|---------|--------|----------|-------|
| Authentication | 🟡 Partial | High | Dev headers (`X-User-Id`); Clerk env vars defined, JWT validation not wired |
| Dashboard | 🟡 Partial | High | Pages exist; not all agent APIs surfaced in UI |
| Job Search | 🟡 Partial | High | API + UI; connectors return mock data — live APIs pending |
| Resume Builder | 🟢 Done | High | Tailored generation + PDF/DOCX + improvement loop |
| ATS Engine | 🟢 Done | High | Scoring, keyword analysis, continuous loop to 95+ |
| Cover Letter | 🟢 Done | High | Multi-version optimizer with quality scoring |
| Job Matching | 🟢 Done | High | Explainable weighted breakdown |
| Auto Apply | 🟡 Partial | Medium | Playwright skeleton; approval gates; CAPTCHA detect |
| Application Tracker | 🟡 Partial | High | Kanban UI + API; reminders/notes need UI polish |
| Memory Engine | 🟢 Done | High | MongoDB + disk + Qdrant; lazy top-k; eviction |
| Brain Layer (Self-Improvement) | 🟢 Done | High | Structured memory, reflection, cross-agent improvement plans — [BRAIN_LAYER.md](./BRAIN_LAYER.md) |
| Reflection Engine | 🟢 Done | High | Post-task reports; disk archive; compression |
| Interview Prep | 🟢 Done | Medium | API endpoint; minimal frontend |
| Recruiter Outreach | 🟢 Done | Medium | Cold email, LinkedIn, follow-up, thank-you |
| Skill Gap Analysis | 🟢 Done | Medium | API + learning roadmap |
| Job Pattern Learning | 🟢 Done | Medium | Trending skills/keywords from descriptions |
| Company Knowledge Base | 🟢 Done | Medium | Per-company hiring intelligence |
| Multi-Agent System | 🟢 Done | High | 13 agents + orchestrator + brain layer |
| n8n Workflows | 🟢 Done | Medium | 5 workflow exports |
| Testing Framework | 🟡 Partial | High | 12 test files; coverage guard; 100% not yet hit |
| CI/CD | 🟢 Done | High | Lint, mypy, pytest, frontend build, Bandit |
| Docker Deployment | 🟢 Done | High | Postgres, Redis, Qdrant, MongoDB, n8n |
| Analytics Dashboard | 🟡 Partial | Medium | Basic counts; charts/trends pending |
| Notifications | 🟡 Partial | Medium | API + n8n email workflow; no push/in-app UI |
| Supabase Storage | 🔴 Pending | Low | Env vars only |
| Rate Limiting | 🔴 Pending | Medium | Config exists; middleware not implemented |
| E2E Tests | 🔴 Pending | Medium | Placeholder script in frontend |
| Enterprise Multi-Tenant | 🔴 Pending | Low | Single-user model today |

**Legend:** 🟢 Done · 🟡 Partial · 🔴 Pending

---

## Current Progress

### Completed (2026-06-30)

**Foundation**
- Monorepo: `backend/` (FastAPI) + `frontend/` (Next.js) + `n8n/` + `docs/`
- Docker Compose with Postgres, Redis, Qdrant, MongoDB, n8n
- `.env.example`, `.gitignore`, GitHub Actions CI
- README, API docs, deployment guide, ER diagram, production checklist

**Backend core**
- Domain models (users, profiles, jobs, applications, outreach, interview prep)
- Repository pattern, dependency injection, structured logging
- 10 job platform connectors (mock implementations, swappable)
- OpenAI + Gemini pluggable AI providers with Langfuse hooks
- Job matching with explainable scores
- Resume service, ATS service, cover letter service, document generator (PDF/DOCX)
- Skill gap, interview prep, outreach, recruiter feedback learner
- Playwright auto-apply service (with approval + CAPTCHA detection)
- Quality evaluation pipeline

**Self-improving agent system**
- 13 specialized agents + orchestrator + brain layer
- Self-Improvement Agent: structured memory, reflection, cross-agent optimization
- Improvement loop (generate → ATS → rewrite → reflect → repeat)
- Cover letter optimizer (N versions, scored, best selected)
- Reflection engine with structured reports

**Memory optimization**
- No historical data in RAM
- MongoDB Atlas for structured metadata (local MongoDB in Docker for dev)
- Local Qdrant for embeddings only
- Disk archive for resume versions and reflections
- Top-k lazy loading + configurable max context size
- Reflection compression + memory eviction

**Frontend**
- Landing page, dashboard layout, sidebar navigation
- Dashboard home (analytics cards), job search, applications kanban
- Profile configuration, settings, skills placeholder page
- Builds successfully with TypeScript + Tailwind

**Automation**
- n8n: scheduled job search, resume/cover letter, auto-apply approval, daily notifications, continuous improvement

**Testing**
- 12 test modules covering matching, evaluation, agents, memory, improvement loop
- `scripts/coverage_guard.py` for auto test stub generation
- `scripts/seed.py` for demo data

---

## Pending Tasks

### P0 — Must have for MVP launch

- [ ] Wire **Clerk authentication** (replace dev `X-User-Id` headers)
- [ ] Connect **at least 2 live job connectors** (Greenhouse public API + Indeed/LinkedIn where ToS allows)
- [ ] Surface **agent APIs in frontend** (improve resume, optimize cover letter, interview prep)
- [ ] Achieve **80%+ test coverage** with integration tests against Docker stack
- [ ] **Push repository to GitHub** (repo cloned empty — code exists locally only)
- [ ] End-to-end smoke test: profile → search → match → resume → apply → track

### P1 — High priority post-MVP

- [ ] Rate limiting middleware
- [ ] Real Playwright auto-apply per platform (Greenhouse, Lever, Ashby forms)
- [ ] Analytics charts (Recharts) on dashboard
- [ ] In-app notifications UI
- [ ] Alembic migrations (currently auto-create tables on startup)
- [ ] Resume generation time benchmarking + configurable timeout
- [ ] Frontend E2E tests (Playwright)

### P2 — Medium priority

- [ ] Supabase resume file storage
- [ ] Email notification provider (SendGrid/SES) wired to n8n
- [ ] LinkedIn OAuth for outreach (where permitted)
- [ ] Mobile-responsive polish on all dashboard pages
- [ ] Admin panel for job pattern insights
- [ ] Webhook API for external integrations

### P3 — Enterprise / scale

- [ ] Multi-tenant organization support
- [ ] Role-based access control (RBAC)
- [ ] Celery/Redis task queue for async job search and auto-apply
- [ ] Kubernetes manifests
- [ ] SOC2-oriented audit log export
- [ ] White-label / B2B API tier

---

## Known Issues

| # | Issue | Severity | Workaround |
|---|-------|----------|------------|
| 1 | Job connectors return **mock data** only | High | Use API directly; swap connector implementations |
| 2 | **Clerk auth not integrated** — dev headers only | High | Pass `X-User-Id` header |
| 3 | **100% coverage not reached** — API integration tests need full deps | Medium | Run unit tests with `--ignore=tests/test_api.py` |
| 4 | **Qdrant optional** — semantic recall degrades gracefully if down | Low | Structured MongoDB recall still works |
| 5 | **MongoDB fallback mode** when `MONGODB_URI` unset | Low | Set URI for production; disk archive still works |
| 6 | Auto-apply **does not submit** in dry-run mode | Medium | Set `approve: true` after review |
| 7 | Skills/interview prep pages are **placeholders** in UI | Low | Use API endpoints directly |
| 8 | Repository **not pushed to GitHub** yet | High | `git push` required |
| 9 | Python 3.14 local venv may fail on some dependency builds | Low | Use Python 3.12 in CI/Docker |
| 10 | Duplicate final resume version write in improvement loop | Low | Harmless; refactor later |

---

## Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Job platform **ToS violations** scraping LinkedIn/Indeed | Legal / account ban | High | Use official APIs; respect robots.txt; mock until licensed |
| **AI hallucination** inventing experience | User trust / rejection | Medium | Truth-preserving rewrite rules; no skill injection without profile match |
| **CAPTCHA/MFA** blocking auto-apply | Automation failure | High | Pause + user approval; never bypass CAPTCHA |
| **MongoDB Atlas free tier limits** | Memory layer degradation | Medium | Disk archive as source of truth; compression |
| **OpenAI/Gemini cost** at scale | OpEx | Medium | Caching, smaller models for scoring, Langfuse monitoring |
| **Low test coverage** shipping bugs | Quality | Medium | Coverage guard in CI; expand integration tests |
| **Single-user architecture** limits growth | Product | Medium | Plan multi-tenant in P3 |
| **Secrets in .env** leaked | Security | Low | Never commit `.env`; production vault |

---

## Future Ideas

*(Never delete — only add. Strike through only if explicitly deprecated.)*

### Product

- AI **salary negotiation coach** with market data integration
- **Portfolio website generator** from master profile
- **Referral network mapper** — find connections at target companies
- **Job alert intelligence** — notify only when match score > threshold
- **Career path simulator** — "what if I learn X for 6 months?"
- **Browser extension** for one-click save job + auto-generate materials
- **WhatsApp/Telegram bot** for daily job digest
- **Voice interview practice** with real-time feedback
- **Resume A/B testing** — track which version gets more callbacks
- **Company culture fit score** from Glassdoor/reviews NLP
- **Visa sponsorship filter** per job and country
- **Freelance/gig mode** alongside full-time search

### AI / Agents

- **Autonomous job application agent** — full loop without human except approval
- **Meta-agent** that tunes other agents' prompts based on outcomes
- **Federated learning** across users (privacy-preserving skill trend aggregation)
- **RAG over user's entire career history** including emails and LinkedIn exports
- **Multi-modal resume** — video intro generation for creative roles
- **Coding assessment prep agent** with LeetCode pattern mapping

### Technical

- **GraphQL API** alongside REST
- **Event sourcing** for application state history
- **Real-time dashboard** via WebSockets
- **Feature flags** (LaunchDarkly / custom)
- **OpenTelemetry** distributed tracing
- **Terraform** for cloud infra
- **ARM64 Docker images** for Apple Silicon servers
- **Offline mode** with local LLM (Ollama) for privacy-sensitive users

### Business

- **Freemium tier** — 5 applications/month free
- **Pro tier** — unlimited + auto-apply + priority support
- **B2B for bootcamps** — bulk student accounts
- **Affiliate with resume review services**
- **White-label for career coaches**

### Integrations

- Google Calendar for interview scheduling
- Notion export for interview prep
- Zapier/Make.com connectors
- Jira/Linear for personal job search project management
- Hacker News "Who is Hiring" scraper (monthly)

---

## Sprint Log

| Date | Sprint focus | Outcome |
|------|--------------|---------|
| 2026-06-30 | Initial platform scaffold | Full monorepo, backend, frontend, Docker, CI, docs |
| 2026-06-30 | Self-improving agent system | 12 agents, reflection, improvement loop, quality gates |
| 2026-06-30 | Memory optimization | MongoDB + disk + Qdrant, lazy top-k, compression, archives |
| 2026-06-30 | Master project plan | This document created |
| 2026-06-30 | **Enterprise architecture scaffold** | Monorepo: `apps/`, `agents/`, `services/`, `core/`, `infra/`, `tests/` — architecture phase only |
| 2026-06-30 | **Brain layer (Self-Improvement Agent)** | Memory + reflection + cross-agent improvement; `docs/BRAIN_LAYER.md` |

---

## How to Update This Document

After every implementation session:

1. Update **Planned Features** status column
2. Move items from **Pending Tasks** to **Current Progress**
3. Add new **Known Issues** and close resolved ones
4. Append to **Sprint Log**
5. Add new ideas to **Future Ideas** (never remove)
6. Refresh **Success Metrics → Current** column

---

## Quick Reference

```bash
# Start everything
docker compose up -d

# Seed demo user
docker compose exec backend python scripts/seed.py

# Improve resume (self-improvement loop)
curl -X POST http://localhost:8000/api/v1/agents/resume/improve \
  -H "X-User-Id: 00000000-0000-0000-0000-000000000001" \
  -H "Content-Type: application/json" \
  -d '{"job_id": "<uuid>"}'

# Run tests + coverage guard
cd backend && python scripts/coverage_guard.py
```

**Demo user ID:** `00000000-0000-0000-0000-000000000001`
