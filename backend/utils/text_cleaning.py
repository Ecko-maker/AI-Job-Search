# backend/utils/text_cleaning.py
# ─────────────────────────────────────────────────────────────
# Text normalization/tokenization helpers used by the local
# (non-LLM) matching logic in backend/job_search.py, and by
# resume_parser.py / jd_analyzer.py before sending text to the LLM.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import re

# Common English stopwords, plus a few job-posting filler words that
# would otherwise pollute keyword-overlap scoring.
STOPWORDS: set[str] = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "for",
    "to", "of", "in", "on", "at", "by", "with", "from", "as", "is",
    "are", "was", "were", "be", "been", "being", "this", "that", "these",
    "those", "it", "its", "we", "you", "your", "our", "they", "their",
    "will", "would", "should", "can", "could", "may", "might", "must",
    "have", "has", "had", "do", "does", "did", "not", "no", "so", "than",
    "up", "out", "about", "into", "over", "under", "again", "further",
    "job", "role", "position", "candidate", "candidates", "responsibilities",
    "requirements", "qualifications", "experience", "years", "etc",
}

# Matches word-ish tokens including things like "C++", "C#", "Node.js".
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]*")


def clean_text(text: str) -> str:
    """Collapse whitespace/newlines and strip. Safe to call on raw
    résumé/JD text before display or before sending to the LLM."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_text(text: str) -> str:
    """Lowercase + collapse whitespace, for case-insensitive comparison."""
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def tokenize(text: str) -> list[str]:
    """Split text into lowercase word-ish tokens, dropping short noise."""
    if not text:
        return []
    tokens = _TOKEN_RE.findall(text.lower())
    return [t for t in tokens if len(t) > 1]


def remove_stopwords(tokens: list[str]) -> list[str]:
    return [t for t in tokens if t not in STOPWORDS]


def extract_keywords(text: str, min_length: int = 3) -> set[str]:
    """Tokenize + strip stopwords -> a set of meaningful keywords.
    Used for local keyword-overlap scoring in job_search.py."""
    tokens = remove_stopwords(tokenize(text))
    return {t for t in tokens if len(t) >= min_length}


def dedupe_list(items: list) -> list[str]:
    """Case-insensitive de-duplication of a list of strings, preserving
    first-seen order and original casing. Non-string/blank entries are
    dropped. Used by resume_parser.py and jd_analyzer.py to clean up
    LLM-extracted skill/requirement lists."""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            continue
        key = item.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item.strip())
    return result


def truncate(text: str, max_chars: int) -> str:
    """Truncate text to max_chars, used to bound LLM prompt size."""
    if not text or len(text) <= max_chars:
        return text or ""
    return text[:max_chars].rstrip() + "..."
