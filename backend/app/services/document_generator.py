import io
from pathlib import Path
from typing import Any

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


class DocumentGenerator:
    """Generate ATS-friendly PDF and DOCX resume files."""

    def __init__(self, storage_dir: str = "storage/resumes") -> None:
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def generate_pdf(self, resume: dict[str, Any], filename: str) -> str:
        path = self.storage_dir / f"{filename}.pdf"
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        y = height - 50

        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, resume.get("name", "Candidate"))
        y -= 25

        c.setFont("Helvetica", 11)
        if summary := resume.get("summary"):
            for line in self._wrap_text(summary, 90):
                c.drawString(50, y, line)
                y -= 14
                if y < 50:
                    c.showPage()
                    y = height - 50

        y -= 10
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "Skills")
        y -= 16
        c.setFont("Helvetica", 10)
        skills = ", ".join(resume.get("skills", []))
        for line in self._wrap_text(skills, 90):
            c.drawString(50, y, line)
            y -= 12

        c.save()
        path.write_bytes(buffer.getvalue())
        return str(path)

    def generate_docx(self, resume: dict[str, Any], filename: str) -> str:
        path = self.storage_dir / f"{filename}.docx"
        doc = Document()
        doc.add_heading(resume.get("name", "Candidate"), 0)
        if summary := resume.get("summary"):
            doc.add_heading("Summary", level=1)
            doc.add_paragraph(summary)
        if skills := resume.get("skills"):
            doc.add_heading("Skills", level=1)
            doc.add_paragraph(", ".join(skills))
        for exp in resume.get("experience", []):
            doc.add_heading(exp.get("title", "Experience"), level=2)
            doc.add_paragraph(exp.get("description", ""))
        doc.save(path)
        return str(path)

    def _wrap_text(self, text: str, width: int) -> list[str]:
        words = text.split()
        lines, current = [], ""
        for word in words:
            if len(current) + len(word) + 1 <= width:
                current = f"{current} {word}".strip()
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
