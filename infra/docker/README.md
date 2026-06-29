# Infrastructure — Docker Compose (Enterprise)

Run from repository root:

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

Or use root `docker-compose.yml` which includes legacy `backend/` + `frontend/` during migration.

## Services

| Service | Port | Purpose |
|---------|------|---------|
| api | 8000 | `apps/api` — enterprise API layer |
| web | 3001 | `apps/web` — scaffold dashboard |
| postgres | 5432 | Transactional DB |
| mongodb | 27017 | Memory metadata |
| qdrant | 6333 | Vector embeddings |
| redis | 6379 | Event bus / cache |
| n8n | 5678 | Automation workflows |
