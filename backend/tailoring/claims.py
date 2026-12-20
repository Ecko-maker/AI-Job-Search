# backend/tailoring/claims.py
# ─────────────────────────────────────────────────────────────
# Deterministic extraction of the claims a tailored line can make:
# numbers, dates, skills and job titles, plus the content-word
# overlap used to verify a line really comes from its source line.
#
# Both sides (source résumé and tailored output) go through the same
# extractors, so a claim is "supported" when the same normalized value
# shows up in the source. Pure functions, no project imports.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import re
from functools import lru_cache

from .skills import SKILLS

# ── Tokens & content words ────────────────────────────────────

STOPWORDS = frozenset("""
a an and are as at be been being by for from has have had in into is it its of on onto or our out over
per so than that the their them then there these they this those through to under up upon via was we
were what when where which while who whom why will with within without you your i my me across also
about after before during more most new other over same such very just all any each both few many
""".split())

# Rephrasing vocabulary: verbs and fillers a rewrite may freely swap in.
# They don't count toward (or against) a line's overlap with its source.
REWRITE_WORDS = frozenset("""
led lead leading spearheaded spearhead drove drive driving delivered deliver delivering owned own
built build building developed develop developing designed design designing implemented implement
created create creating launched launch shipped ship engineered engineer architected architect
improved improve improving enhanced enhance optimized optimize optimised streamlined streamline
boosted boost increased increase increasing reduced reduce reducing decreased decrease cut cutting
accelerated accelerate achieved achieve managed manage managing oversaw oversee coordinated coordinate
collaborated collaborate partnered partner worked work working supported support helped help
established establish initiated initiate introduced introduce transformed transform modernized
modernize executed execute performed perform utilized utilize used use using leveraged leverage
successfully effectively efficiently significantly key core critical various multiple several
resulting result results ensuring ensure enabling enable strategic cross functional cross-functional
""".split())

_WORD_RE = re.compile(r"[a-z0-9][a-z0-9+#./\-]*[a-z0-9+#]|[a-z0-9]")

_IRREGULAR = {
    "built": "build", "led": "lead", "ran": "run", "wrote": "write", "grew": "grow", "drove": "drive",
    "made": "make", "won": "win", "began": "begin", "taught": "teach", "brought": "bring", "bought": "buy",
    "sold": "sell", "held": "hold", "kept": "keep", "met": "meet", "chose": "choose", "gave": "give",
}


def stem(word: str) -> str:
    w = _IRREGULAR.get(word, word)
    for suffix, repl, min_len in (("ies", "y", 5), ("ing", "", 6), ("ed", "", 5), ("es", "", 5), ("s", "", 4)):
        if w.endswith(suffix) and len(w) >= min_len:
            return w[: len(w) - len(suffix)] + repl
    return w


def content_words(text: str) -> set[str]:
    """Stemmed words that carry meaning (no stopwords, no rephrasing verbs, no bare numbers)."""
    out = set()
    for tok in _WORD_RE.findall((text or "").lower()):
        tok = tok.strip(".-/")
        if not tok or tok in STOPWORDS or tok in REWRITE_WORDS or tok.replace(",", "").replace(".", "").isdigit():
            continue
        out.add(stem(tok))
    return out


def support(tailored: str, source: str) -> float:
    """Share of the tailored line's content words found in the source text (0-1)."""
    t = content_words(tailored)
    if not t:
        return 1.0 if normalize_space(tailored).lower() == normalize_space(source).lower() else 0.0
    return len(t & content_words(source)) / len(t)


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


# ── Numbers ───────────────────────────────────────────────────

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "hundred": 100, "dozen": 12,
}
_SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mm": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9}

_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9.])"
    r"(?P<cur>[$€£])?\s?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s?(?P<suf>%|percent\b|x\b|×|k\b|thousand\b|mm\b|m\b|million\b|bn\b|b\b|billion\b))?"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_NUMBER_WORD_RE = re.compile(r"\b(" + "|".join(_NUMBER_WORDS) + r")\b", re.IGNORECASE)


def _is_year(num: str, cur: str | None, suf: str | None) -> bool:
    return not cur and not suf and len(num) == 4 and 1950 <= int(num) <= 2049


def extract_numbers(text: str) -> set[tuple[str, float]]:
    """Normalized numeric claims as (kind, value): kind is 'pct', 'mult' or 'num'.

    "$1.2M" and "$1,200,000" → ('num', 1200000.0); "40%"/"40 percent" →
    ('pct', 40.0); "3x" → ('mult', 3.0); "five" → ('num', 5.0).
    Four-digit years (1950-2049) are dates, not numbers.
    """
    out: set[tuple[str, float]] = set()
    for m in _NUMBER_RE.finditer(text or ""):
        num, cur, suf = m.group("num"), m.group("cur"), (m.group("suf") or "").lower()
        if _is_year(num, cur, suf or None):
            continue
        value = float(num.replace(",", ""))
        if suf in ("%", "percent"):
            out.add(("pct", round(value, 4)))
        elif suf in ("x", "×"):
            out.add(("mult", round(value, 4)))
        else:
            out.add(("num", round(value * _SCALE.get(suf, 1), 4)))
    for m in _NUMBER_WORD_RE.finditer(text or ""):
        out.add(("num", float(_NUMBER_WORDS[m.group(1).lower()])))
    return out


def format_number(claim: tuple[str, float]) -> str:
    kind, value = claim
    v = int(value) if value == int(value) else value
    return f"{v}%" if kind == "pct" else f"{v}x" if kind == "mult" else f"{v:,}" if isinstance(v, int) else str(v)


# ── Dates ─────────────────────────────────────────────────────

_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
_YEAR_RE = re.compile(r"(?<!\d)(19[5-9]\d|20[0-4]\d)(?!\d)")
_MONTH_YEAR_RE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+(19[5-9]\d|20[0-4]\d)\b",
    re.IGNORECASE,
)
_QUARTER_RE = re.compile(r"\b(Q[1-4])\s*'?(19[5-9]\d|20[0-4]\d|\d{2})?\b")


def extract_dates(text: str) -> set[str]:
    """Normalized date claims: 'YYYY', 'YYYY-MM' (month named) and 'Qn' / 'Qn-YYYY'."""
    text = text or ""
    out = {y for y in _YEAR_RE.findall(text)}
    for mon, year in _MONTH_YEAR_RE.findall(text):
        out.add(f"{year}-{_MONTHS[mon[:3].lower()]:02d}")
    for q, year in _QUARTER_RE.findall(text):
        year = ("20" + year) if len(year) == 2 else year
        out.add(f"{q.upper()}-{year}" if year else q.upper())
    return out


# ── Skills ────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _skill_patterns() -> list[tuple[str, re.Pattern]]:
    pats = []
    for canonical, aliases, case_sensitive in SKILLS:
        forms = sorted({canonical, *aliases}, key=len, reverse=True)
        body = "|".join(re.escape(f) for f in forms)
        flags = 0 if case_sensitive else re.IGNORECASE
        pats.append((canonical, re.compile(rf"(?<![\w+#.])(?:{body})(?![\w+#])", flags)))
    return pats


_TECH_TOKEN_RES = [
    re.compile(r"\b[a-z]+[A-Z][A-Za-z]*\b|\b[A-Z][a-z]+[A-Z][A-Za-z]*\b"),            # CamelCase: PyTorch, iOS
    re.compile(r"\b[A-Za-z]+\d+[A-Za-z0-9]*\b"),                                       # letter+digit: EC2, S3
    re.compile(r"\b[A-Z]{2,6}s?\b"),                                                   # acronyms: AWS, APIs
    re.compile(r"(?<![\w.])(?:[A-Za-z]+(?:\+\+|#)|\.[A-Z][A-Za-z]+|[A-Za-z]+\.js)(?![\w])"),  # C++, C#, .NET, Node.js
]
_NOT_SKILLS = frozenset("i a an ok us usa uk eu ceo cto cfo coo cio vp svp evp hr pm am id".split())


def _canonical_token(tok: str) -> str:
    t = tok.lower()
    if len(t) > 3 and tok[:-1].isupper() and t.endswith("s"):  # APIs → api
        t = t[:-1]
    return t


def extract_skills(text: str, extra_terms: frozenset[str] = frozenset()) -> dict[str, str]:
    """{canonical skill: surface form} found in text.

    Sources: the curated vocabulary (skills.py, with aliases), tokens that look
    like technology names (CamelCase, letter+digit, acronyms, C++/.NET/Node.js),
    and any `extra_terms` (lower-cased) — e.g. skills pulled from a job ad.
    """
    text = text or ""
    found: dict[str, str] = {}
    vocab_spans: list[tuple[int, int]] = []
    for canonical, pat in _skill_patterns():
        for m in pat.finditer(text):
            found.setdefault(canonical, m.group(0))
            vocab_spans.append(m.span())

    def inside_vocab(span):
        return any(a <= span[0] and span[1] <= b for a, b in vocab_spans)

    for rx in _TECH_TOKEN_RES:
        for m in rx.finditer(text):
            if inside_vocab(m.span()):
                continue
            canon = _canonical_token(m.group(0))
            if canon in _NOT_SKILLS or canon in found:
                continue
            found[canon] = m.group(0)

    low = text.lower()
    seen = {k.lower() for k in found}
    for term in extra_terms:
        if term and term not in seen and re.search(rf"(?<![\w+#.]){re.escape(term)}(?![\w+#])", low):
            found[term] = term
    return found


def mentions(text: str, canonical: str) -> bool:
    """Does text mention this skill (canonical or any alias, case-insensitive)?"""
    forms = {canonical}
    for c, aliases, _ in SKILLS:
        if c.lower() == canonical.lower():
            forms |= {c, *aliases}
    low = (text or "").lower()
    # optional plural: "APIs" mentions "api"
    return any(re.search(rf"(?<![\w+#.]){re.escape(f.lower())}(?:s|es)?(?![\w+#])", low) for f in forms)


# ── Titles ────────────────────────────────────────────────────

_ROLE = (r"engineer|developer|scientist|analyst|designer|manager|architect|consultant|specialist|"
         r"administrator|researcher|director|strategist|recruiter|accountant|lead")
_TITLE_RES = [
    # seniority + (up to two words) + singular role noun: "Senior Data Engineer", "Lead Developer"
    re.compile(rf"\b(?:senior|sr\.?|junior|jr\.?|lead|principal|staff|chief|head)\s+(?:[A-Za-z]+\s+){{0,4}}?(?:{_ROLE})\b(?!s)",
               re.IGNORECASE),
    # role claimed in context: "as a Product Manager", "promoted to Engineering Manager"
    re.compile(rf"\b(?:as|promoted to|served as|working as|role of|title of)\s+(?:an?\s+|the\s+)?((?:[A-Za-z]+\s+){{0,3}}?(?:{_ROLE}))\b(?!s)",
               re.IGNORECASE),
    # executive / founder titles
    re.compile(r"\b(?:CTO|CEO|CFO|COO|CIO|VP|SVP|EVP|Vice President|Co-?founder|Founder|Head of [A-Z][a-z]+)\b"),
]


def normalize_title(title: str) -> str:
    t = normalize_space(title).lower()
    t = re.sub(r"\bsr\.?(?=\s|$)", "senior", t)
    t = re.sub(r"\bjr\.?(?=\s|$)", "junior", t)
    t = re.sub(r"^(?:as|promoted to|served as|working as|role of|title of)\s+(?:an?\s+|the\s+)?", "", t)
    return t.replace("cofounder", "co-founder")


def extract_titles(text: str) -> set[str]:
    out = set()
    for rx in _TITLE_RES:
        for m in rx.finditer(text or ""):
            out.add(normalize_title(m.group(1) if m.groups() else m.group(0)))
    return out


# ── New proper nouns ──────────────────────────────────────────
# Tools, employers, certifications and the like are usually capitalised
# mid-sentence. A capitalised term the résumé never mentions is a new
# claim even when it isn't in the skills vocabulary ("using Storybook").

_CAP_TOKEN_RE = re.compile(r"[A-Za-z][\w+#.&\-]*")
_MONTH_WORDS = frozenset("january february march april may june july august september october november december "
                         "jan feb mar apr jun jul aug sep sept oct nov dec present".split())
_CLAUSE_BREAK = re.compile(r"[.:;!?|—–\-•(]\s*$")


def new_terms(text: str, resume_text: str) -> list[str]:
    """Runs of capitalised words (not at the start of a clause) containing a
    word the résumé never uses, e.g. "Storybook", "Design Systems", "Go"."""
    resume_low = (resume_text or "").lower()

    def known(word: str) -> bool:
        w = word.lower().strip(".-")
        forms = {w, w[:-1] if w.endswith("s") else w, w[:-2] if w.endswith("es") else w}
        return any(f and re.search(rf"(?<![\w]){re.escape(f)}(?:s|es)?(?![\w])", resume_low) for f in forms)

    runs: list[list[str]] = []
    prev_end = None
    for m in _CAP_TOKEN_RE.finditer(text or ""):
        tok, before = m.group(0), text[: m.start()]
        capital = tok[0].isupper() and len(tok) > 1 and tok.lower() not in _MONTH_WORDS
        clause_start = not before.strip() or bool(_CLAUSE_BREAK.search(before))
        if capital and not clause_start:
            if runs and prev_end is not None and text[prev_end:m.start()].strip() == "":
                runs[-1].append(tok)
            else:
                runs.append([tok])
            prev_end = m.end()
        else:
            prev_end = None
    return [" ".join(r) for r in runs if any(not known(t) for t in r)]
