# Deployment Guide

## Production Deployment (Docker)

### 1. Environment

Copy `.env.example` to `.env` and set production values:

```bash
APP_ENV=production
APP_SECRET_KEY=$(openssl rand -hex 32)
ENCRYPTION_KEY=$(openssl rand -base64 32)
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql+asyncpg://user:pass@postgres:5432/jobagent
```

### 2. Build and deploy

```bash
docker compose -f docker-compose.yml build
docker compose up -d
docker compose exec backend python scripts/seed.py  # optional
```

### 3. Reverse proxy (recommended)

Place nginx or Caddy in front:

- `app.yourdomain.com` → frontend:3000
- `api.yourdomain.com` → backend:8000
- `n8n.yourdomain.com` → n8n:5678

Enable TLS with Let's Encrypt.

### 4. Database migrations

For production schema changes, use Alembic:

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

Tables are auto-created on startup for development.

## Cloud Options

### AWS
- ECS/Fargate for containers
- RDS PostgreSQL
- ElastiCache Redis
- S3 or Supabase for resume storage

### Vercel + Railway
- Frontend on Vercel
- Backend + Postgres + Redis on Railway
- Qdrant Cloud for vectors

## n8n Setup

1. Access http://your-n8n-host:5678
2. Import workflows from `n8n/workflows/`
3. Configure credentials (SMTP for notifications)
4. Activate workflows

## Monitoring

- **Langfuse**: Set `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` for AI observability
- **Structured logs**: JSON logs via structlog
- **Health checks**: `GET /api/v1/health`

## Scaling

- Run multiple backend replicas behind a load balancer
- Use Celery + Redis for async job search and auto-apply queues
- Separate Playwright workers for browser automation
