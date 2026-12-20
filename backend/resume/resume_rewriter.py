# backend/resume/resume_rewriter.py
# ─────────────────────────────────────────────────────────────
# Rewrites / tailors résumé text with the LLM, then runs every output
# line through backend/tailoring/checker.py. Lines that add skills,
# titles, numbers or dates not in the original are blocked; the
# report says why and the final text keeps the original line instead.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from backend.config import settings
from backend.tailoring.checker import CheckReport
from backend.tailoring.pipeline import tailor_resume
from backend.utils.llm_client import call_llm
from backend.utils.text_cleaning import truncate
from shared.constants import MAX_RESUME_CHARS


def _llm(prompt: str, system: str) -> dict:
    return call_llm(prompt, system=system, max_tokens=settings.CLAUDE_MAX_TOKENS)


def rewrite_resume(resume_text: str, target_role: str, job_description: str = "") -> CheckReport:
    """
    Tailor résumé text for a target role (and optionally a job description).
    Returns the checker's report: per-line status, issues and final text.

    Raises ValueError if resume_text or target_role is empty, and
    tailoring.pipeline.TailoringError if the LLM output is unusable.
    Line structure is kept (no whitespace collapsing) because the checker
    cites source lines by number.
    """
    if not (resume_text or "").strip():
        raise ValueError("Resume text is empty.")
    target_role = (target_role or "").strip()
    if not target_role:
        raise ValueError("Target role is required.")
    return tailor_resume(
        truncate(resume_text.strip(), MAX_RESUME_CHARS),
        _llm,
        target_role=target_role,
        job_text=(job_description or "").strip(),
    )
