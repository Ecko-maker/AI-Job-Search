# backend/matching/pipeline.py
# ─────────────────────────────────────────────────────────────
# I/O wrappers around scoring.py: embed → rank → LLM rerank → combine.
# `rank_jobs` is sync (spec_main / evals), `rank_jobs_async` is for the
# async FastAPI app. Both degrade instead of failing:
#   embedding API error → lexical TF-IDF (recorded in `embedder`)
#   rerank error/garbage → embedding-only scores with the reason saying so
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from .embeddings import LEXICAL_NAME, Embedder
from .scoring import (
    RERANK_SYSTEM,
    MatchResult,
    build_rerank_prompt,
    combine,
    job_text,
    lexical_embed,
    parse_rerank_response,
    rank_by_similarity,
)

# rerank_call(prompt, system) -> parsed JSON (dict/list) or raw text
RerankCall = Callable[[str, str], object]
AsyncRerankCall = Callable[[str, str], Awaitable[object]]

DEFAULT_TOP_K = 10


def _embed_with_fallback(embed: Embedder, name: str, texts: list[str]) -> tuple[list[list[float]], str]:
    try:
        return embed(texts), name
    except Exception as e:
        if name == LEXICAL_NAME:
            raise
        return lexical_embed(texts), f"{LEXICAL_NAME} (fallback: {name} failed with {type(e).__name__})"


def _prepare(resume_text: str, jobs: list[dict], vecs: list[list[float]], top_k: int):
    ranked = rank_by_similarity(vecs[0], vecs[1:])
    top = ranked[:top_k]
    # Short positional ids for the LLM; mapped back to job indexes after parsing.
    label_to_index = {f"J{n}": idx for n, (idx, _) in enumerate(top, start=1)}
    candidates = [{"id": label, "text": job_text(jobs[idx])} for label, idx in label_to_index.items()]
    prompt = build_rerank_prompt(resume_text, candidates)
    return ranked, label_to_index, prompt


def _finish(jobs, ranked, top_k, label_to_index, raw, error, embedder) -> list[MatchResult]:
    rerank: dict[int, dict] = {}
    if error is None:
        parsed = parse_rerank_response(raw, list(label_to_index))
        rerank = {label_to_index[label]: item for label, item in parsed.items()}
        if not rerank:
            error = "unparseable response"
    return combine(jobs, ranked, top_k, rerank, embedder, rerank_error=error)


def rank_jobs(
    resume_text: str,
    jobs: list[dict],
    *,
    embed: Embedder,
    embedder_name: str,
    rerank_call: RerankCall | None,
    top_k: int = DEFAULT_TOP_K,
) -> list[MatchResult]:
    if not jobs:
        return []
    vecs, embedder = _embed_with_fallback(embed, embedder_name, [resume_text] + [job_text(j) for j in jobs])
    ranked, label_to_index, prompt = _prepare(resume_text, jobs, vecs, top_k)

    raw, error = None, None
    if rerank_call is None:
        error = "no LLM configured"
    else:
        try:
            raw = rerank_call(prompt, RERANK_SYSTEM)
        except Exception as e:
            error = type(e).__name__
    return _finish(jobs, ranked, top_k, label_to_index, raw, error, embedder)


async def rank_jobs_async(
    resume_text: str,
    jobs: list[dict],
    *,
    embed: Embedder,
    embedder_name: str,
    rerank_call: AsyncRerankCall | None,
    top_k: int = DEFAULT_TOP_K,
) -> list[MatchResult]:
    if not jobs:
        return []
    texts = [resume_text] + [job_text(j) for j in jobs]
    loop = asyncio.get_running_loop()
    vecs, embedder = await loop.run_in_executor(None, _embed_with_fallback, embed, embedder_name, texts)
    ranked, label_to_index, prompt = _prepare(resume_text, jobs, vecs, top_k)

    raw, error = None, None
    if rerank_call is None:
        error = "no LLM configured"
    else:
        try:
            raw = await rerank_call(prompt, RERANK_SYSTEM)
        except Exception as e:
            error = type(e).__name__
    return _finish(jobs, ranked, top_k, label_to_index, raw, error, embedder)
