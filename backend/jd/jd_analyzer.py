# backend/jd/jd_analyzer.py
# ─────────────────────────────────────────────────────────────
# Extracts structured data (skills, requirements, seniority) from
# job description text using the LLM. Output shape matches
# backend.schemas.JDAnalyzeResponse.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from backend.utils.llm_client import call_llm
from backend.utils.text_cleaning import clean_text, dedupe_list, truncate
from shared.constants import MAX_JD_CHARS
from shared.types import SeniorityLevel

_SYSTEM_PROMPT = """You are an expert job description analyst. Extract structured \
data from the job description and return ONLY valid JSON in exactly this shape, \
no commentary:

{
  "title": "",
  "skills": [],
  "requirements": [],
  "seniority": "entry",
  "summary": ""
}

Rules:
- "title" is the job title as stated, or your best inference if not explicit.
- "skills" is a flat list of technical and professional skills/tools mentioned \
or clearly implied. No duplicates.
- "requirements" is a list of concrete requirements/qualifications (years of \
experience, degree, certifications, etc.), each as a short phrase.
- "seniority" must be EXACTLY one of: "intern", "entry", "mid", "senior", "lead", \
"principal", "unknown". Infer it from the title and years-of-experience language.
- "summary" is a 2-3 sentence plain-language summary of the role.
- Return ONLY the JSON object. No markdown fences, no explanation."""

_VALID_SENIORITY = {level.value for level in SeniorityLevel}


def analyze_jd(jd_text: str) -> dict:
    """
    Analyze job description text into a dict matching
    schemas.JDAnalyzeResponse: {title, skills, requirements, seniority, summary}.

    Raises ValueError if jd_text is empty after cleaning.
    """
    cleaned = clean_text(jd_text)
    if not cleaned:
        raise ValueError("Job description text is empty.")

    prompt = f"Analyze this job description:\n\n{truncate(cleaned, MAX_JD_CHARS)}"
    result = call_llm(prompt, system=_SYSTEM_PROMPT)

    skills = result.get("skills")
    requirements = result.get("requirements")

    seniority_raw = str(result.get("seniority") or "").strip().lower()
    seniority = seniority_raw if seniority_raw in _VALID_SENIORITY else SeniorityLevel.UNKNOWN.value

    return {
        "title": str(result.get("title") or ""),
        "skills": dedupe_list(skills if isinstance(skills, list) else []),
        "requirements": dedupe_list(requirements if isinstance(requirements, list) else []),
        "seniority": seniority,
        "summary": str(result.get("summary") or ""),
    }
