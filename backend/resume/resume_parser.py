# backend/resume/resume_parser.py
# ─────────────────────────────────────────────────────────────
# Extracts structured data (skills, experience, raw text) from
# résumé text using the LLM. Output shape matches
# backend.schemas.ResumeProfile.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from backend.utils.llm_client import call_llm
from backend.utils.text_cleaning import clean_text, dedupe_list, truncate
from shared.constants import MAX_RESUME_CHARS

_SYSTEM_PROMPT = """You are an expert résumé parser. Extract structured data from the \
résumé text and return ONLY valid JSON in exactly this shape, no commentary:

{
  "skills": ["Python", "SQL", "..."],
  "experience": [
    {
      "title": "",
      "company": "",
      "start_date": "",
      "end_date": "",
      "is_current": false,
      "bullets": ["", ""]
    }
  ],
  "target_role": ""
}

Rules:
- "skills" is a single flat list of technical and professional skills (tools, \
languages, frameworks, methodologies). No categories, no duplicates.
- "experience" is ordered most-recent first.
- "target_role" is your best guess at the role this person is aiming for, based \
on their most recent title and overall trajectory. Empty string if unclear.
- Dates as written in the résumé (e.g. "Jan 2022", "2022"). Use "Present" for \
end_date when is_current is true.
- Return ONLY the JSON object. No markdown fences, no explanation."""


def _normalize_experience(raw_experience: list) -> list[dict]:
    experience: list[dict] = []
    for entry in raw_experience:
        if not isinstance(entry, dict):
            continue
        experience.append({
            "title": str(entry.get("title") or ""),
            "company": str(entry.get("company") or ""),
            "start_date": str(entry.get("start_date") or ""),
            "end_date": str(entry.get("end_date") or ""),
            "is_current": bool(entry.get("is_current", False)),
            "bullets": [b for b in (entry.get("bullets") or []) if isinstance(b, str)],
        })
    return experience


def parse_resume(resume_text: str) -> dict:
    """
    Parse raw résumé text into a dict matching schemas.ResumeProfile:
    {raw_text, skills, experience, target_role}.

    Raises ValueError if resume_text is empty after cleaning.
    """
    cleaned = clean_text(resume_text)
    if not cleaned:
        raise ValueError("Resume text is empty.")

    prompt = f"Parse this résumé:\n\n{truncate(cleaned, MAX_RESUME_CHARS)}"
    result = call_llm(prompt, system=_SYSTEM_PROMPT)

    skills_raw = result.get("skills")
    if isinstance(skills_raw, dict):
        # Defensive: flatten a categorized shape ({"technical": [...], ...})
        # if the LLM ignores the flat-list instruction.
        flattened: list = []
        for value in skills_raw.values():
            if isinstance(value, list):
                flattened.extend(value)
        skills_raw = flattened
    if not isinstance(skills_raw, list):
        skills_raw = []

    experience_raw = result.get("experience")
    if not isinstance(experience_raw, list):
        experience_raw = []

    return {
        "raw_text": cleaned,
        "skills": dedupe_list(skills_raw),
        "experience": _normalize_experience(experience_raw),
        "target_role": str(result.get("target_role") or ""),
    }
