# shared/constants.py
# ─────────────────────────────────────────────────────────────
# Shared constants for the job-search-assistant slice.
# Used by backend matching/parsing logic and frontend defaults.
# ─────────────────────────────────────────────────────────────

# ── Match scoring weights (must sum to 100) ─────────────────────
SKILL_OVERLAP_WEIGHT = 50
TITLE_RELEVANCE_WEIGHT = 25
KEYWORD_OVERLAP_WEIGHT = 25

# ── Job search defaults ──────────────────────────────────────────
DEFAULT_NUM_RESULTS = 10
MIN_NUM_RESULTS = 1
MAX_NUM_RESULTS = 50
DEFAULT_LOCATION = "Remote"

# ── Text limits sent to the LLM (keeps prompts/costs bounded) ──
MAX_RESUME_CHARS = 12000
MAX_JD_CHARS = 6000
MAX_JOB_DESCRIPTION_CHARS = 4000

# ── LLM defaults ──────────────────────────────────────────────
# Model names live only in backend/config.py (CLAUDE_MODEL / GEMINI_MODEL env).
DEFAULT_MAX_TOKENS = 2048

# ── Match score bands (for UI labeling) ─────────────────────────
SCORE_BAND_STRONG = 80
SCORE_BAND_MODERATE = 50

# ── Backend API base URL (used by the Streamlit frontend) ──────
# Port 8001: this standalone slice runs separately from the existing
# production backend (backend/main.py), which owns port 8000.
BACKEND_URL = "http://localhost:8001"
