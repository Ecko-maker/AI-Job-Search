# backend/services/matcher.py
# ─────────────────────────────────────────────────────────────
# Match scoring for the main app: embeddings (server Gemini key,
# settings.EMBEDDING_MODEL) + LLM rerank on the user's tier client.
# Logic lives in matching/; this file only wires in config + tier.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from config import settings
from matching.embeddings import make_embedder
from matching.pipeline import rank_jobs_async
from matching.scoring import MatchResult


async def score_jobs(user, resume_text: str, jobs: list[dict], top_k: int | None = None) -> list[MatchResult]:
    """One MatchResult per job (use .job_index to map back), best first.
    The top-K by embedding similarity get an LLM score + reason; the rest
    keep match_score=None with a reason saying they weren't reranked."""
    from services.ai.router import get_ai_client

    embed, embedder_name = make_embedder(settings.GEMINI_API_KEY, settings.EMBEDDING_MODEL)
    try:
        rerank_call = get_ai_client(user).complete_json
    except ValueError:  # no LLM key configured for this tier
        rerank_call = None
    return await rank_jobs_async(
        resume_text,
        jobs,
        embed=embed,
        embedder_name=embedder_name,
        rerank_call=rerank_call,
        top_k=top_k or settings.MATCH_RERANK_TOP_K,
    )


def apply_result(job: dict, result: MatchResult) -> dict:
    """Copy a MatchResult onto a job dict as match_score + match_details."""
    job["match_score"] = result.match_score
    job["match_details"] = result.to_dict()
    return job
