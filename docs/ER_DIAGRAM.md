# Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : has
    USERS ||--o{ APPLICATIONS : tracks
    USERS ||--o{ JOB_MATCH_SCORES : receives
    USERS ||--o{ SKILL_GAP_ANALYSES : has
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : generates

    JOBS ||--o{ APPLICATIONS : applied_to
    JOBS ||--o{ JOB_MATCH_SCORES : scored_for
    JOBS ||--o{ SKILL_GAP_ANALYSES : analyzed_for

    APPLICATIONS ||--o{ OUTREACH_MESSAGES : has
    APPLICATIONS ||--o| INTERVIEW_PREPS : has

    USERS {
        uuid id PK
        string clerk_id UK
        string email UK
        string full_name
        timestamp created_at
    }

    USER_PROFILES {
        uuid id PK
        uuid user_id FK
        json desired_titles
        json skills
        int years_experience
        json preferred_locations
        enum work_mode
        int salary_min
        int salary_max
        json master_resume
        json projects
        json certifications
    }

    JOBS {
        uuid id PK
        string external_id
        enum source
        string title
        string company
        string location
        text description
        json required_skills
        json nice_to_have_skills
        string apply_url
    }

    APPLICATIONS {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        enum status
        text notes
        float ats_score
        json auto_apply_log
        bool requires_approval
        timestamp submitted_at
    }

    JOB_MATCH_SCORES {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        float overall_score
        text explanation
        json breakdown
    }

    OUTREACH_MESSAGES {
        uuid id PK
        uuid application_id FK
        string message_type
        text body
    }

    INTERVIEW_PREPS {
        uuid id PK
        uuid application_id FK
        text company_research
        json technical_questions
        json behavioral_questions
    }

    SKILL_GAP_ANALYSES {
        uuid id PK
        uuid user_id FK
        uuid job_id FK
        json missing_skills
        json learning_roadmap
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        string title
        text body
        bool is_read
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        string action
        string resource_type
        json details
    }
```

## Application Status Flow

```
saved → applied → interview → assessment → offer
                    ↓              ↓
                rejected      withdrawn
```
