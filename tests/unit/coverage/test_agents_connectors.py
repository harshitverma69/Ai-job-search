"""Coverage tests for job search connectors with mocked httpx."""

from __future__ import annotations

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.job_search_agent.connectors import build_connectors
from agents.job_search_agent.connectors.ashby import AshbyConnector
from agents.job_search_agent.connectors.career_page import CareerPageConnector
from agents.job_search_agent.connectors.greenhouse import GreenhouseConnector
from agents.job_search_agent.connectors.indeed import IndeedConnector
from agents.job_search_agent.connectors.lever import LeverConnector
from agents.job_search_agent.connectors.linkedin import LinkedInConnector
from agents.job_search_agent.connectors.naukri import NaukriConnector
from agents.job_search_agent.connectors.wellfound import WellfoundConnector
from agents.job_search_agent.schemas import SearchQuery


def _mock_httpx_client(*, get=None, post=None, status_code=200, json_data=None, text=""):
    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = json_data or {}
    mock_response.text = text

    mock_client = MagicMock()
    if get is not None:
        mock_client.get = get
    else:
        mock_client.get = AsyncMock(return_value=mock_response)
    if post is not None:
        mock_client.post = post
    else:
        mock_client.post = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    return mock_client


@pytest.mark.asyncio
async def test_naukri_empty_keyword_returns_empty():
    connector = NaukriConnector()
    assert await connector.search_jobs(SearchQuery(keywords=[])) == []


@pytest.mark.asyncio
async def test_naukri_success_parses_jobs():
    payload = {
        "jobDetails": [
            {
                "title": "Backend Engineer",
                "companyName": "Acme",
                "placeholders": [{"label": "Remote"}],
                "jobDescription": "Python APIs",
                "applyUrl": "https://example.com/apply",
                "tagsAndSkills": "Python, FastAPI",
                "createdDate": "2026-01-01",
            },
            {"title": "", "companyName": "Skip"},
        ]
    }
    mock_client = _mock_httpx_client(json_data=payload)
    with patch("agents.job_search_agent.connectors.naukri.httpx.AsyncClient", return_value=mock_client):
        jobs = await NaukriConnector().search_jobs(SearchQuery(keywords=["Python"], location="Remote", limit=5))
    assert len(jobs) == 1
    assert jobs[0].company == "Acme"
    assert jobs[0].source == "naukri"


@pytest.mark.asyncio
async def test_naukri_non_200_and_exception():
    mock_client = _mock_httpx_client(status_code=500)
    with patch("agents.job_search_agent.connectors.naukri.httpx.AsyncClient", return_value=mock_client):
        assert await NaukriConnector().search_jobs(SearchQuery(keywords=["Python"])) == []

    failing_client = AsyncMock()
    failing_client.get = AsyncMock(side_effect=RuntimeError("network"))
    failing_client.__aenter__ = AsyncMock(return_value=failing_client)
    failing_client.__aexit__ = AsyncMock(return_value=None)
    with patch("agents.job_search_agent.connectors.naukri.httpx.AsyncClient", return_value=failing_client):
        assert await NaukriConnector().search_jobs(SearchQuery(keywords=["Python"])) == []


@pytest.mark.asyncio
async def test_indeed_requires_publisher(monkeypatch):
    from core.config import get_settings

    monkeypatch.setenv("INDEED_PUBLISHER", "")
    get_settings.cache_clear()
    connector = IndeedConnector()
    assert await connector.search_jobs(SearchQuery(keywords=["Engineer"])) == []


@pytest.mark.asyncio
async def test_indeed_success(monkeypatch):
    import agents.job_search_agent.connectors.indeed as indeed_mod
    from core.config import get_settings

    monkeypatch.setenv("INDEED_PUBLISHER", "pub-123")
    get_settings.cache_clear()
    assert get_settings().indeed_publisher == "pub-123"
    payload = {
        "results": [
            {
                "jobtitle": "Data Engineer",
                "company": "DataCo",
                "formattedLocation": "NYC",
                "snippet": "ETL pipelines",
                "url": "https://indeed.com/view/1",
                "date": "2026-01-02",
            }
        ]
    }
    mock_client = _mock_httpx_client(json_data=payload)
    with patch.object(indeed_mod.httpx, "AsyncClient", return_value=mock_client):
        jobs = await IndeedConnector().search_jobs(SearchQuery(keywords=["Data"], location="NYC"))
    assert len(jobs) == 1
    assert jobs[0].title == "Data Engineer"


@pytest.mark.asyncio
async def test_greenhouse_lever_ashby_connectors():
    gh_payload = {"jobs": [{"title": "Eng", "location": {"name": "Remote"}, "content": "Build", "absolute_url": "https://gh.com/j/1", "updated_at": "2026-01-01"}]}
    gh_client = _mock_httpx_client(json_data=gh_payload)
    with patch("agents.job_search_agent.connectors.greenhouse.httpx.AsyncClient", return_value=gh_client):
        gh_jobs = await GreenhouseConnector().search_jobs(SearchQuery(keywords=["Eng"], preferred_companies=["acme"]))
    assert gh_jobs[0].company == "acme"

    assert await GreenhouseConnector().search_jobs(SearchQuery(keywords=["Eng"])) == []

    lever_payload = [{"text": "PM", "categories": {"location": ["SF"]}, "descriptionPlain": "Roadmaps", "hostedUrl": "https://lever.co/j/1", "createdAt": "2026-01-01"}]
    lever_client = _mock_httpx_client(json_data=lever_payload)
    with patch("agents.job_search_agent.connectors.lever.httpx.AsyncClient", return_value=lever_client):
        lever_jobs = await LeverConnector().search_jobs(SearchQuery(keywords=["PM"], preferred_companies=["startup"]))
    assert lever_jobs[0].title == "PM"

    ashby_payload = {"jobs": [{"title": "Designer", "location": "Remote", "descriptionPlain": "UI", "jobUrl": "https://ashby.com/j/1", "publishedAt": "2026-01-01"}]}
    ashby_client = _mock_httpx_client()
    ashby_client.post = AsyncMock(return_value=ashby_client.get.return_value)
    ashby_client.get.return_value.json.return_value = ashby_payload
    with patch("agents.job_search_agent.connectors.ashby.httpx.AsyncClient", return_value=ashby_client):
        ashby_jobs = await AshbyConnector().search_jobs(SearchQuery(keywords=["Design"], preferred_companies=["org"]))
    assert ashby_jobs[0].title == "Designer"


@pytest.mark.asyncio
async def test_career_page_connector():
    assert await CareerPageConnector().search_jobs(SearchQuery(keywords=["Eng"], preferred_companies=["not-a-url"])) == []

    mock_client = _mock_httpx_client(text="<html><body>Hiring engineers</body></html>")
    with patch("agents.job_search_agent.connectors.career_page.httpx.AsyncClient", return_value=mock_client):
        jobs = await CareerPageConnector().search_jobs(
            SearchQuery(keywords=["Engineer"], preferred_companies=["https://careers.example.com/jobs"], location="Remote")
        )
    assert len(jobs) == 1
    assert jobs[0].source == "career_page"

    bad_client = _mock_httpx_client(status_code=404)
    with patch("agents.job_search_agent.connectors.career_page.httpx.AsyncClient", return_value=bad_client):
        assert await CareerPageConnector().search_jobs(
            SearchQuery(keywords=["Engineer"], preferred_companies=["https://careers.example.com/jobs"])
        ) == []


@pytest.mark.asyncio
async def test_wellfound_and_linkedin_skeletons():
    mock_client = _mock_httpx_client()
    with patch("agents.job_search_agent.connectors.wellfound.httpx.AsyncClient", return_value=mock_client):
        assert await WellfoundConnector().search_jobs(SearchQuery(keywords=[])) == []
        assert await WellfoundConnector().search_jobs(SearchQuery(keywords=["Startup"])) == []

    with patch("agents.job_search_agent.connectors.linkedin.httpx.AsyncClient", return_value=mock_client):
        assert await LinkedInConnector().search_jobs(SearchQuery(keywords=[])) == []
        assert await LinkedInConnector().search_jobs(SearchQuery(keywords=["Engineer"])) == []


def test_build_connectors_registry():
    mock_connectors = build_connectors(["linkedin", "unknown", "naukri"], use_mock=False)
    assert len(mock_connectors) == 2
    mock_only = build_connectors(["linkedin"], use_mock=True)
    assert len(mock_only) == 1
    assert mock_only[0].source_name == "mock"
