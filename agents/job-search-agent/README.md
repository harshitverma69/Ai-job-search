# Job Search Agent

Production-grade agent for discovering, normalizing, deduplicating, filtering, enriching, and storing jobs from multiple platforms.

## Pipeline

```text
Input Query → Source Connectors → Normalization → Deduplication → Filtering → Enrichment → DB Storage → Events
```

## Supported sources

`linkedin`, `indeed`, `wellfound`, `naukri`, `greenhouse`, `lever`, `ashby`, `career_page`, `mock`

## Usage

```python
from core.base_agent import AgentContext
from core.schemas import JobSearchInput
from agents.job_search_agent import JobSearchAgent

agent = JobSearchAgent()
output = await agent.run(
    JobSearchInput(
        keywords=["Python Engineer"],
        location="Remote",
        remote=True,
        sources=["mock"],
        use_mock_connectors=True,
    ),
    AgentContext(user_id="user-1"),
)
```

## Events emitted

`JOB_FOUND`, `JOB_NORMALIZED`, `JOB_DEDUPLICATED`, `JOB_FILTERED`, `JOB_ENRICHED`, `JOB_STORED`, `JOB_SOURCE_FAILED`

## Storage

- MongoDB `jobs` collection (via `JobStore`)
- Qdrant `jobs_vectors` collection for embeddings
