# API Documentation (Enterprise Layer)

Base URL: `http://localhost:8000/api/v1`

## Health

```
GET /health
```

## Events

```
GET /events/?limit=50
```

Returns published domain events from the in-process event bus.

## Agents

```
GET  /agents/
POST /agents/{agent_name}/run
```

### Run job search agent

```json
POST /agents/job_search/run
{
  "user_id": "uuid",
  "input": {
    "titles": ["Software Engineer"],
    "locations": ["Remote"],
    "limit": 50
  }
}
```

## Legacy API

Full business logic API remains at legacy `backend/` during migration.
See [docs/API.md](../API.md).
