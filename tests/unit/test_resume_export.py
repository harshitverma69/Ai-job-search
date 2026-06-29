from pathlib import Path

import pytest

from agents.resume_agent.engine.generator import generate_resume_markdown, validate_resume_structure
from agents.resume_agent.export import ResumeExporter


def test_validate_resume_structure_detects_missing_sections():
    errors = validate_resume_structure("# Name only")
    assert errors


def test_generated_resume_has_required_sections(sample_profile, sample_job):
    resume = generate_resume_markdown(sample_profile, sample_job)
    assert validate_resume_structure(resume) == []


@pytest.mark.asyncio
async def test_exporter_writes_pdf_and_docx(tmp_path, sample_profile, sample_job):
    exporter = ResumeExporter(export_root=tmp_path)
    resume = generate_resume_markdown(sample_profile, sample_job)
    pdf_url, docx_url = await exporter.export(resume_markdown=resume, resume_id="resume1", version=1)
    assert Path(pdf_url).exists()
    assert Path(docx_url).exists()
