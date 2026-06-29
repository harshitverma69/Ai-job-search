"""
REST API route contracts.
Implementation in apps/api MUST match these paths.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteContract:
    method: str
    path: str
    description: str
    auth_required: bool = False


API_ROUTES: tuple[RouteContract, ...] = (
    # Auth
    RouteContract("POST", "/auth/register", "Register new user"),
    RouteContract("POST", "/auth/login", "Login and receive JWT"),
    RouteContract("POST", "/auth/logout", "Logout current session", auth_required=True),
    RouteContract("GET", "/auth/me", "Get current authenticated user", auth_required=True),
    # Users
    RouteContract("GET", "/users/profile", "Get user profile", auth_required=True),
    RouteContract("PUT", "/users/profile", "Update user profile", auth_required=True),
    RouteContract("GET", "/users/preferences", "Get user preferences", auth_required=True),
    RouteContract("PUT", "/users/preferences", "Update user preferences", auth_required=True),
    # Jobs
    RouteContract("GET", "/jobs", "List jobs"),
    RouteContract("POST", "/jobs/search", "Search jobs across platforms"),
    RouteContract("GET", "/jobs/{job_id}", "Get job detail"),
    RouteContract("POST", "/jobs/sync", "Sync jobs from external sources", auth_required=True),
    # Resume
    RouteContract("POST", "/resume/generate", "Generate tailored resume", auth_required=True),
    RouteContract("GET", "/resume", "List user resumes", auth_required=True),
    RouteContract("GET", "/resume/{resume_id}", "Get resume by ID", auth_required=True),
    RouteContract("POST", "/resume/optimize", "Optimize resume for job", auth_required=True),
    RouteContract("POST", "/resume/export", "Export resume PDF/DOCX", auth_required=True),
    # ATS
    RouteContract("POST", "/ats/score", "Score resume ATS compatibility", auth_required=True),
    RouteContract("POST", "/ats/improve", "Improve resume ATS score", auth_required=True),
    RouteContract("GET", "/ats/history/{resume_id}", "ATS score history", auth_required=True),
    # Cover letter
    RouteContract("POST", "/cover-letter/generate", "Generate cover letter", auth_required=True),
    RouteContract("GET", "/cover-letter/{cover_letter_id}", "Get cover letter", auth_required=True),
    RouteContract("POST", "/cover-letter/regenerate", "Regenerate cover letter", auth_required=True),
    # Applications
    RouteContract("POST", "/applications/apply", "Submit job application", auth_required=True),
    RouteContract("GET", "/applications", "List applications", auth_required=True),
    RouteContract("GET", "/applications/{application_id}", "Get application detail", auth_required=True),
    RouteContract("PUT", "/applications/{application_id}/status", "Update application status", auth_required=True),
    # Memory
    RouteContract("POST", "/memory/store", "Store semantic memory", auth_required=True),
    RouteContract("GET", "/memory/search", "Search semantic memory", auth_required=True),
    RouteContract("POST", "/memory/reflect", "Reflect on stored memory", auth_required=True),
    # Reflection
    RouteContract("POST", "/reflection/run", "Run reflection cycle", auth_required=True),
    RouteContract("GET", "/reflection/history", "Reflection history", auth_required=True),
    # Platform
    RouteContract("GET", "/health", "Service health check"),
    RouteContract("GET", "/events", "List domain events"),
    RouteContract("GET", "/agents", "List registered agents"),
)
