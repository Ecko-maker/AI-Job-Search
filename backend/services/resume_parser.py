# backend/services/resume_parser.py
# ─────────────────────────────────────────────────────────────
# Extracts raw text from PDF and DOCX résumé files.
# Then routes to the correct AI client for parsing + scoring.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
from pathlib import Path
import io


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF."""
    import fitz
    text_parts = []
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text("text"))
    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract plain text from DOCX bytes using python-docx."""
    from docx import Document
    doc        = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text.strip())
    return "\n".join(paragraphs).strip()


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Auto-detect file type and extract text. Raises ValueError for unsupported types."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext == ".docx":
        return extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Upload PDF or DOCX.")


async def process_resume(file_bytes: bytes, filename: str, user) -> dict:
    """
    Full pipeline:
    1. Extract raw text
    2. Parse into structured JSON via AI
    3. Score ATS compatibility via AI
    Returns all results in one dict.
    """
    from services.ai.router import get_ai_client

    raw_text = extract_text(file_bytes, filename)
    if not raw_text.strip():
        raise ValueError("Could not extract text from this file. Try a different format.")

    client = get_ai_client(user)
    parsed = await client.parse_resume(raw_text)
    ats    = await client.score_ats(raw_text)

    return {
        "raw_text": raw_text,
        "parsed":   parsed,
        "ats":      ats,
    }
