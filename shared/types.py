# shared/types.py
# ─────────────────────────────────────────────────────────────
# Lightweight shared vocabulary (enums) used across backend
# modules. Data *shapes* (ResumeProfile, JobListing, request/
# response bodies) live in backend/schemas.py, not here.
# ─────────────────────────────────────────────────────────────

from enum import Enum


class SeniorityLevel(str, Enum):
    INTERN = "intern"
    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"
    UNKNOWN = "unknown"


class JobSource(str, Enum):
    MOCK = "mock"
    MANUAL = "manual"


class MatchBand(str, Enum):
    """Qualitative label for a numeric match_score, used by the frontend."""
    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"
