# backend/schemas.py
# ─────────────────────────────────────────────────────────────
# Pydantic request/response models for the job-search-assistant
# API slice (backend/main.py, backend/job_search.py, backend/resume/,
# backend/jd/). Kept separate from the existing DB-backed models
# in backend/models/.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from pydantic import BaseModel, Field

from shared.constants import DEFAULT_NUM_RESULTS, MAX_NUM_RESULTS, MIN_NUM_RESULTS
from shared.types import JobSource, SeniorityLevel


# ── Shared building blocks ──────────────────────────────────────

class Experience(BaseModel):
    title: str
    company: str
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False
    bullets: list[str] = []


class ResumeProfile(BaseModel):
    raw_text: str
    skills: list[str] = []
    experience: list[Experience] = []
    target_role: str = ""


class JobListing(BaseModel):
    id: str
    title: str
    company: str
    location: str = ""
    description: str = ""
    url: str = ""
    source: JobSource = JobSource.MOCK
    required_skills: list[str] = []
    # Match fields are filled only when a résumé is given (see backend/matching).
    match_score: int | None = Field(default=None, ge=0, le=100)
    match_reason: str = ""
    embedding_similarity: float | None = None
    match_method: str = ""
    matched_skills: list[str] = []
    missing_skills: list[str] = []


# ── /resume/parse ───────────────────────────────────────────────

class ResumeParseRequest(BaseModel):
    resume_text: str


# Output of /resume/parse is a ResumeProfile — no separate response model needed.


# ── /resume/rewrite ─────────────────────────────────────────────

class ResumeRewriteRequest(BaseModel):
    resume_text: str
    target_role: str
    job_description: str = ""      # optional: tailor to a specific ad


class TailorIssue(BaseModel):
    kind: str                      # unmapped | number | date | skill | title | term
    value: str
    detail: str


class TailoredLine(BaseModel):
    index: int
    text: str                      # the line as the LLM wrote it
    cited: list[int]               # source line ids the LLM cited
    mapped: list[int]              # source line ids the checker used
    auto_mapped: bool
    support: float
    issues: list[TailorIssue] = []
    status: str                    # approved | blocked
    source_text: list[str] = []


class ResumeRewriteResponse(BaseModel):
    rewritten_text: str            # approved lines + original text in place of blocked ones
    approved_count: int
    blocked_count: int
    lines: list[TailoredLine]


# ── /jd/analyze ──────────────────────────────────────────────────

class JDAnalyzeRequest(BaseModel):
    jd_text: str


class JDAnalyzeResponse(BaseModel):
    skills: list[str] = []
    requirements: list[str] = []
    seniority: SeniorityLevel = SeniorityLevel.UNKNOWN
    title: str = ""
    summary: str = ""


# ── /jobs/search ─────────────────────────────────────────────────

class JobSearchRequest(BaseModel):
    query: str
    location: str = ""
    num_results: int = Field(default=DEFAULT_NUM_RESULTS, ge=MIN_NUM_RESULTS, le=MAX_NUM_RESULTS)
    resume_profile: ResumeProfile | None = None


class JobSearchResponse(BaseModel):
    jobs: list[JobListing]
    total_results: int
    query: str
    location: str = ""


# ── /jobs/match ──────────────────────────────────────────────────

class JobMatchRequest(BaseModel):
    resume_profile: ResumeProfile
    job: JobListing


class JobMatchResponse(BaseModel):
    match_score: int | None = Field(default=None, ge=0, le=100)
    reason: str                       # why this score — always present
    embedding_similarity: float
    llm_score: int | None = None
    method: str                       # embedding+llm_rerank | embedding_only
    embedder: str                     # e.g. gemini:gemini-embedding-001 or lexical-tfidf
    matched_skills: list[str] = []
    missing_skills: list[str] = []
