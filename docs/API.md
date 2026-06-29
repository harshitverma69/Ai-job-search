# API Reference

Base URL: `http://localhost:8000/api/v1`

Authentication: Pass `X-User-Id` or `X-Clerk-Id` header (Clerk JWT validation in production).

## Users & Profile

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/users` | Create user |
| GET | `/profile` | Get user profile |
| PUT | `/profile` | Create/update profile |

## Jobs

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/jobs/search` | Search across platforms |
| GET | `/jobs` | List recent jobs |
| GET | `/jobs/{id}` | Get job details |
| GET | `/jobs/{id}/match` | Compute match score |
| GET | `/jobs/{id}/skill-gap` | Skill gap analysis |

## Resume & Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/resume/generate` | Generate tailored resume (PDF/DOCX) |
| POST | `/resume/ats-analyze?job_id=` | ATS compatibility analysis |
| POST | `/cover-letter/generate` | Generate cover letter |

## Applications

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/applications` | List applications (filter by status, search) |
| POST | `/applications` | Create application |
| PATCH | `/applications/{id}` | Update status/notes |
| GET | `/applications/analytics` | Pipeline analytics |

## Automation

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auto-apply` | Playwright auto-apply |
| POST | `/outreach/generate` | Generate recruiter messages |
| POST | `/applications/{id}/interview-prep` | Interview preparation |

## Notifications

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/notifications` | List notifications |

## Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health check |

## Job Search Request Body

```json
{
  "titles": ["Software Engineer"],
  "locations": ["Remote"],
  "sources": ["linkedin", "indeed", "greenhouse"],
  "limit": 50
}
```

## Profile Request Body

```json
{
  "desired_titles": ["Software Engineer"],
  "skills": ["Python", "FastAPI", "React"],
  "years_experience": 6,
  "preferred_locations": ["Remote"],
  "work_mode": "remote",
  "salary_min": 140000,
  "salary_max": 200000,
  "master_resume": { "summary": "...", "experience": [] }
}
```
