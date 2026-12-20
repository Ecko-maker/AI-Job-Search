# backend/matching/scoring.py
# ─────────────────────────────────────────────────────────────
# Match scoring: embedding retrieval + LLM rerank, with a reason
# kept for every score.
#
# Pure functions only — no network, no project imports — so the
# same logic serves backend/main.py (imported as `matching.*`),
# backend/spec_main.py (`backend.matching.*`), tests and evals.
#
# Pipeline (see pipeline.py for the I/O wrappers):
#   1. embed résumé + each job, rank jobs by cosine similarity
#   2. send the top-K to an LLM that returns score + reason per job
#   3. final match_score = LLM score; similarity is kept as evidence
#   Jobs the LLM didn't score keep match_score=None and say why.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass, field

METHOD_RERANKED = "embedding+llm_rerank"
METHOD_EMBEDDING_ONLY = "embedding_only"      # rerank failed / returned nothing for this job
METHOD_NOT_RERANKED = "not_reranked"          # outside the top-K sent to the LLM

MAX_JOB_CHARS = 3000
MAX_RESUME_CHARS = 8000


@dataclass
class MatchResult:
    job_id: str
    job_index: int                   # position in the input `jobs` list
    match_score: int | None          # 0-100, None when not scored by the LLM
    reason: str                      # always non-empty: why this score (or why no score)
    embedding_similarity: float      # cosine similarity résumé↔job, rounded
    embedding_rank: int              # 1 = most similar
    llm_score: int | None = None
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    method: str = METHOD_NOT_RERANKED
    embedder: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ── Vectors ───────────────────────────────────────────────────

def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity in [-1, 1]; 0.0 when either vector is all zeros."""
    if len(a) != len(b):
        raise ValueError(f"vector length mismatch: {len(a)} vs {len(b)}")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.\-]*[a-z0-9+#]|[a-z0-9]")
_STOP = frozenset(
    "a an and are as at be by for from has have in is it its of on or our the their to was were will with "
    "you your we us this that these those".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOP]


def lexical_embed(texts: list[str]) -> list[list[float]]:
    """TF-IDF vectors over the given batch — the offline fallback embedder
    used when no embedding API is configured. Labelled 'lexical-tfidf' in
    results so it's never mistaken for a semantic embedding."""
    docs = [Counter(tokenize(t)) for t in texts]
    vocab = sorted({term for d in docs for term in d})
    index = {term: i for i, term in enumerate(vocab)}
    n = len(docs)
    df = Counter(term for d in docs for term in d)
    idf = {term: math.log((1 + n) / (1 + df[term])) + 1 for term in vocab}
    vectors = []
    for d in docs:
        v = [0.0] * len(vocab)
        for term, count in d.items():
            v[index[term]] = (1 + math.log(count)) * idf[term]
        vectors.append(v)
    return vectors


def job_text(job: dict) -> str:
    """The text of a job that gets embedded and shown to the reranker."""
    parts = [job.get("title", ""), job.get("company", "")]
    skills = job.get("required_skills") or job.get("tags") or []
    if skills:
        parts.append("Skills: " + ", ".join(str(s) for s in skills))
    parts.append(job.get("description", ""))
    return "\n".join(p for p in parts if p)[:MAX_JOB_CHARS]


def job_id(job: dict, fallback_index: int) -> str:
    for key in ("id", "external_id", "apply_url", "url"):
        if job.get(key):
            return str(job[key])
    return f"job-{fallback_index}"


# ── Stage 1: embedding retrieval ──────────────────────────────

def rank_by_similarity(resume_vec: list[float], job_vecs: list[list[float]]) -> list[tuple[int, float]]:
    """(job_index, similarity) sorted most-similar first; ties keep input order."""
    sims = [(i, cosine_similarity(resume_vec, v)) for i, v in enumerate(job_vecs)]
    return sorted(sims, key=lambda p: (-p[1], p[0]))


# ── Stage 2: LLM rerank prompt + parsing ─────────────────────

RERANK_SYSTEM = (
    "You are a strict technical recruiter scoring how well ONE candidate's résumé fits each job. "
    "Judge only from evidence written in the résumé; never assume skills or experience that are not stated. "
    "Return ONLY valid JSON."
)


def build_rerank_prompt(resume_text: str, candidates: list[dict]) -> str:
    """candidates: [{"id", "text"}]. Asks for one score + reason per id."""
    jobs_block = "\n\n".join(f'<job id="{c["id"]}">\n{c["text"]}\n</job>' for c in candidates)
    return f"""Score the candidate against every job below.

Scoring scale (0-100):
- 85-100: meets nearly all core requirements with direct, stated evidence
- 65-84: meets most core requirements; gaps are learnable
- 40-64: partial fit; important requirements missing
- 0-39: different role or field

For each job give a one- or two-sentence reason that names the specific résumé evidence for the score
and the most important gap. Skills listed must appear in the job text; mark a skill "matched" only if
the résumé states it.

Return JSON exactly in this shape, one entry per job id, no other text:
{{"results": [{{"id": "<job id>", "score": 0, "reason": "", "matched_skills": [], "missing_skills": []}}]}}

<resume>
{resume_text[:MAX_RESUME_CHARS]}
</resume>

<jobs>
{jobs_block}
</jobs>"""


def _clean_skill_list(value) -> list[str]:
    if not isinstance(value, list):
        return []
    return [s.strip() for s in value if isinstance(s, str) and s.strip()][:15]


def parse_rerank_response(raw, candidate_ids: list[str]) -> dict[str, dict]:
    """Validate the LLM's rerank output.

    Accepts the parsed JSON (dict/list) or a JSON string. Returns
    {job_id: {"score", "reason", "matched_skills", "missing_skills"}} for
    entries that name a known id, carry a numeric score and a non-empty
    reason. Anything else is dropped (those jobs fall back to embedding-only).
    """
    if isinstance(raw, str):
        text = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if not match:
                return {}
            try:
                raw = json.loads(match.group(0))
            except json.JSONDecodeError:
                return {}

    items = raw.get("results") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return {}

    known = set(candidate_ids)
    out: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        jid = str(item.get("id", ""))
        if jid not in known or jid in out:
            continue
        score = item.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or math.isnan(score):
            continue
        reason = item.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            continue
        out[jid] = {
            "score": int(round(max(0.0, min(100.0, float(score))))),
            "reason": reason.strip(),
            "matched_skills": _clean_skill_list(item.get("matched_skills")),
            "missing_skills": _clean_skill_list(item.get("missing_skills")),
        }
    return out


# ── Combine ───────────────────────────────────────────────────

def similarity_score(similarity: float) -> int:
    """Embedding-only fallback score: raw cosine similarity as a percentage."""
    return int(round(max(0.0, min(1.0, similarity)) * 100))


def combine(
    jobs: list[dict],
    ranked: list[tuple[int, float]],
    top_k: int,
    rerank: dict[int, dict] | None,
    embedder: str,
    rerank_error: str | None = None,
) -> list[MatchResult]:
    """Build one MatchResult per job.

    `rerank` is keyed by the job's index in `jobs` (values as returned by
    parse_rerank_response). Order: LLM-scored jobs by score (ties → higher
    similarity), then embedding-only top-K jobs, then the rest by similarity.
    Every result carries a reason; unscored ones say why they're unscored.
    """
    rerank = rerank or {}
    total = len(ranked)
    results: list[MatchResult] = []

    for rank, (idx, sim) in enumerate(ranked, start=1):
        jid = job_id(jobs[idx], idx)
        sim_r = round(sim, 4)
        base = dict(job_id=jid, job_index=idx, embedding_similarity=sim_r, embedding_rank=rank, embedder=embedder)

        if rank <= top_k and idx in rerank:
            r = rerank[idx]
            results.append(MatchResult(
                match_score=r["score"], llm_score=r["score"], reason=r["reason"],
                matched_skills=r["matched_skills"], missing_skills=r["missing_skills"],
                method=METHOD_RERANKED, **base,
            ))
        elif rank <= top_k:
            why = f"LLM rerank unavailable ({rerank_error})" if rerank_error else "LLM rerank returned no valid score for this job"
            results.append(MatchResult(
                match_score=similarity_score(sim),
                reason=f"{why}; score is embedding similarity only ({sim_r:.2f}, rank {rank} of {total}).",
                method=METHOD_EMBEDDING_ONLY, **base,
            ))
        else:
            results.append(MatchResult(
                match_score=None,
                reason=f"Not reranked: embedding similarity {sim_r:.2f} ranked {rank} of {total}, outside the top {top_k} sent to the LLM.",
                method=METHOD_NOT_RERANKED, **base,
            ))

    order = {METHOD_RERANKED: 0, METHOD_EMBEDDING_ONLY: 1, METHOD_NOT_RERANKED: 2}
    results.sort(key=lambda m: (order[m.method], -(m.match_score or 0), -m.embedding_similarity, m.embedding_rank))
    return results
