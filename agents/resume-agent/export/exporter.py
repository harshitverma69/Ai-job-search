"""Export resume markdown to PDF and DOCX."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4


class ResumeExporter:
    """Writes export artifacts to a local directory (disk-backed URLs)."""

    def __init__(self, export_root: Path | None = None) -> None:
        self._export_root = export_root or Path("data/exports/resumes")
        self._export_root.mkdir(parents=True, exist_ok=True)

    async def export(self, *, resume_markdown: str, resume_id: str, version: int) -> tuple[str, str]:
        base_name = f"{resume_id}_v{version}_{uuid4().hex[:8]}"
        pdf_path = self._export_root / f"{base_name}.pdf"
        docx_path = self._export_root / f"{base_name}.docx"

        await self._write_pdf(pdf_path, resume_markdown)
        await self._write_docx(docx_path, resume_markdown)
        return str(pdf_path), str(docx_path)

    async def _write_pdf(self, path: Path, markdown: str) -> None:
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            pdf.set_font("Helvetica", size=11)
            for line in markdown.splitlines():
                safe = line.encode("latin-1", errors="replace").decode("latin-1")
                pdf.multi_cell(0, 6, safe)
            pdf.output(str(path))
        except Exception:
            path.write_text(markdown, encoding="utf-8")

    async def _write_docx(self, path: Path, markdown: str) -> None:
        try:
            from docx import Document

            document = Document()
            for line in markdown.splitlines():
                if line.startswith("# "):
                    document.add_heading(line[2:].strip(), level=1)
                elif line.startswith("## "):
                    document.add_heading(line[3:].strip(), level=2)
                elif line.startswith("### "):
                    document.add_heading(line[4:].strip(), level=3)
                elif line.startswith("- "):
                    document.add_paragraph(line[2:].strip(), style="List Bullet")
                elif line.strip():
                    document.add_paragraph(line.strip())
            document.save(str(path))
        except Exception:
            path.write_text(markdown, encoding="utf-8")
