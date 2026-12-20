# backend/tailoring/checker.py
# ─────────────────────────────────────────────────────────────
# The tailoring checker. Every tailored line must map to one or more
# source lines of the original résumé, and may only make claims the
# source supports. A line is BLOCKED (and the user is shown why) when:
#
#   unmapped  – it cites no valid source line and none matches well enough
#   number    – a number not present in its cited source line(s)
#   date      – a year / month / quarter not present in its cited line(s)
#   skill     – a skill/tool not mentioned anywhere in the résumé
#   title     – a job title not present anywhere in the résumé
#   term      – a capitalised tool/employer/certification the résumé never mentions
#
# Numbers and dates are checked against the cited lines (a real number
# moved onto a different achievement is still a false claim); skills
# and titles against the whole résumé. Blocked lines are replaced by
# their original source text in the final output.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .claims import (
    extract_dates,
    extract_numbers,
    extract_skills,
    extract_titles,
    format_number,
    mentions,
    new_terms,
    normalize_space,
    normalize_title,
    support,
)

MIN_SUPPORT = 0.4          # share of a line's content words that must come from its cited lines
STATUS_APPROVED = "approved"
STATUS_BLOCKED = "blocked"

_BULLET_PREFIX = re.compile(r"^\s*(?:[-*•●▪‣◦·–—]+|\(?\d{1,2}[.)])\s+")


@dataclass
class SourceLine:
    id: int          # 1-based, shown to the LLM as L<id>
    text: str        # original line, bullet marker stripped


@dataclass
class Issue:
    kind: str        # unmapped | number | date | skill | title | term
    value: str
    detail: str


@dataclass
class LineCheck:
    index: int                      # position in the tailored output
    text: str                       # the tailored line as written by the LLM
    cited: list[int]                # source line ids the LLM cited
    mapped: list[int]               # ids actually used for checking
    auto_mapped: bool               # True if the checker had to find the source itself
    support: float                  # content-word overlap with mapped lines (0-1)
    issues: list[Issue] = field(default_factory=list)
    status: str = STATUS_APPROVED
    source_text: list[str] = field(default_factory=list)  # mapped source lines, for display/fallback


@dataclass
class CheckReport:
    lines: list[LineCheck]

    @property
    def approved(self) -> list[LineCheck]:
        return [c for c in self.lines if c.status == STATUS_APPROVED]

    @property
    def blocked(self) -> list[LineCheck]:
        return [c for c in self.lines if c.status == STATUS_BLOCKED]

    def final_lines(self) -> list[str]:
        """Approved lines as tailored; blocked lines replaced by their original
        source line(s), unless an approved line already covers that source.
        Unmapped lines (no real source) are dropped, not replaced — their
        citation can't be trusted. No duplicates."""
        covered = {i for c in self.approved for i in c.mapped}
        out: list[str] = []
        for c in self.lines:
            if c.status == STATUS_APPROVED:
                texts = [c.text]
            elif any(i.kind == "unmapped" for i in c.issues):
                texts = []
            else:
                texts = [t for i, t in zip(c.mapped, c.source_text) if i not in covered]
                covered.update(c.mapped)
            for text in texts:
                if text not in out:
                    out.append(text)
        return out

    def to_dict(self) -> dict:
        return {
            "lines": [asdict(c) for c in self.lines],
            "approved_count": len(self.approved),
            "blocked_count": len(self.blocked),
            "final_text": "\n".join(self.final_lines()),
        }


def split_source_lines(resume_text: str) -> list[SourceLine]:
    """Non-empty lines of the résumé, bullet markers stripped, numbered from 1."""
    lines = []
    for raw in (resume_text or "").splitlines():
        text = normalize_space(_BULLET_PREFIX.sub("", raw))
        if text:
            lines.append(SourceLine(id=len(lines) + 1, text=text))
    return lines


def _best_source(text: str, sources: list[SourceLine]) -> tuple[list[int], float]:
    best_id, best = None, 0.0
    for s in sources:
        sc = support(text, s.text)
        if sc > best:
            best_id, best = s.id, sc
    return ([best_id] if best_id is not None else []), best


def check_line(
    index: int,
    text: str,
    cited: list[int],
    sources: list[SourceLine],
    resume_text: str,
    jd_terms: frozenset[str] = frozenset(),
) -> LineCheck:
    by_id = {s.id: s for s in sources}
    text = normalize_space(_BULLET_PREFIX.sub("", text or ""))
    valid = [i for i in dict.fromkeys(cited) if i in by_id]

    mapped, auto = valid, False
    sup = support(text, " ".join(by_id[i].text for i in valid)) if valid else 0.0
    if sup < MIN_SUPPORT:
        # Citation missing or doesn't back the line: look for the real source.
        best_ids, best = _best_source(text, sources)
        if best > sup:
            mapped, sup, auto = best_ids, best, True

    check = LineCheck(index=index, text=text, cited=list(cited), mapped=mapped, auto_mapped=auto,
                      support=round(sup, 3), source_text=[by_id[i].text for i in mapped])
    issues = check.issues

    if not mapped or sup < MIN_SUPPORT:
        cited_txt = ", ".join(f"L{i}" for i in cited) or "none"
        issues.append(Issue("unmapped", text[:80],
                            f"No source line backs this (cited: {cited_txt}; best overlap {sup:.0%}, need {MIN_SUPPORT:.0%})."))

    source_txt = " ".join(check.source_text)
    where = ", ".join(f"L{i}" for i in mapped) or "the résumé"

    for claim in sorted(extract_numbers(text) - extract_numbers(source_txt)):
        issues.append(Issue("number", format_number(claim), f"Not in the cited source line(s) {where}."))

    for d in sorted(extract_dates(text) - extract_dates(source_txt)):
        issues.append(Issue("date", d, f"Not in the cited source line(s) {where}."))

    for canonical, surface in sorted(extract_skills(text, jd_terms).items()):
        if not mentions(resume_text, canonical) and not mentions(resume_text, surface):
            issues.append(Issue("skill", surface, "Not mentioned anywhere in the original résumé."))

    resume_titles_text = normalize_title(resume_text)
    for title in sorted(extract_titles(text)):
        if title not in resume_titles_text:
            issues.append(Issue("title", title, "This title does not appear in the original résumé."))

    reported = " ".join(i.value.lower() for i in issues)
    for term in new_terms(text, resume_text):
        if term.lower() not in reported:
            issues.append(Issue("term", term, "Not mentioned anywhere in the original résumé (tool, employer, certification…)."))

    if issues:
        check.status = STATUS_BLOCKED
    return check


def check_tailored(resume_text: str, tailored: list[dict], job_text: str = "") -> CheckReport:
    """Check tailored lines against the original résumé.

    tailored: [{"text": str, "source_lines": [int, ...]}] — source line ids as
    numbered by split_source_lines (the LLM sees them as L1, L2, ...).
    job_text: optional job description; skills it names get extra scrutiny
    (they're the ones a model is tempted to add).
    """
    sources = split_source_lines(resume_text)
    jd_terms = frozenset(k.lower() for k in extract_skills(job_text)) if job_text else frozenset()
    return CheckReport([
        check_line(i, item.get("text", ""), list(item.get("source_lines") or []), sources, resume_text, jd_terms)
        for i, item in enumerate(tailored)
        if normalize_space(item.get("text", ""))
    ])
