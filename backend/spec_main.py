# backend/spec_main.py
# ─────────────────────────────────────────────────────────────
# Standalone FastAPI entry point for the job-search-assistant
# spec slice. Separate from the existing production app at
# backend/main.py (which owns port 8000) — this app has no auth,
# no database, and no shared state with it.
#
# Run from the repo root (so `backend` and `shared` resolve as
# packages via backend/__init__.py):
#   uvicorn backend.spec_main:app --reload --port 8001
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.jd.jd_analyzer import analyze_jd
from backend.job_search import matched_skills, missing_skills, search_jobs
from backend.matching.embeddings import make_embedder
from backend.matching.pipeline import rank_jobs
from backend.matching.scoring import METHOD_RERANKED, MatchResult
from backend.resume.resume_parser import parse_resume
from backend.resume.resume_rewriter import rewrite_resume
from backend.tailoring.pipeline import TailoringError
from backend.utils.llm_client import call_llm
from shared.constants import MAX_NUM_RESULTS
from backend.schemas import (
    JDAnalyzeRequest,
    JDAnalyzeResponse,
    JobListing,
    JobMatchRequest,
    JobMatchResponse,
    JobSearchRequest,
    JobSearchResponse,
    ResumeParseRequest,
    ResumeProfile,
    ResumeRewriteRequest,
    ResumeRewriteResponse,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Job Search Assistant — Spec API",
    version="0.1.0",
    description="Standalone résumé/JD/job-matching API.",
)


# ── Match scoring (embeddings + Claude rerank) ───────────────

def _rerank_call(prompt: str, system: str) -> dict:
    return call_llm(prompt, system=system, max_tokens=settings.CLAUDE_MAX_TOKENS)


def _score_jobs(resume_text: str, jobs: list[dict], top_k: int) -> list[MatchResult]:
    embed, embedder_name = make_embedder(settings.GEMINI_API_KEY, settings.EMBEDDING_MODEL)
    return rank_jobs(
        resume_text,
        jobs,
        embed=embed,
        embedder_name=embedder_name,
        rerank_call=_rerank_call if settings.ANTHROPIC_API_KEY else None,
        top_k=top_k,
    )


def _skills(result: MatchResult, job: dict, resume: dict) -> tuple[list[str], list[str]]:
    """LLM's skill lists when it scored the job, else exact required-skill overlap."""
    if result.method == METHOD_RERANKED:
        return result.matched_skills, result.missing_skills
    return matched_skills(job, resume), missing_skills(job, resume)


@app.get("/health", tags=["Health"])
async def health() -> dict:
    return {"status": "ok"}


# ── /resume/parse ────────────────────────────────────────────

@app.post("/resume/parse", response_model=ResumeProfile, tags=["Resume"])
async def resume_parse(req: ResumeParseRequest) -> ResumeProfile:
    try:
        profile = parse_resume(req.resume_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"resume/parse failed: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="Résumé parsing failed. Try again.")
    return ResumeProfile(**profile)


# ── /resume/rewrite ──────────────────────────────────────────

@app.post("/resume/rewrite", response_model=ResumeRewriteResponse, tags=["Resume"])
async def resume_rewrite(req: ResumeRewriteRequest) -> ResumeRewriteResponse:
    try:
        report = rewrite_resume(req.resume_text, req.target_role, req.job_description)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except TailoringError as e:
        raise HTTPException(status_code=502, detail=f"Résumé rewrite failed: {e}")
    except Exception as e:
        logger.error(f"resume/rewrite failed: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="Résumé rewrite failed. Try again.")
    out = report.to_dict()
    return ResumeRewriteResponse(
        rewritten_text=out["final_text"],
        approved_count=out["approved_count"],
        blocked_count=out["blocked_count"],
        lines=out["lines"],
    )


# ── /jd/analyze ───────────────────────────────────────────────

@app.post("/jd/analyze", response_model=JDAnalyzeResponse, tags=["JD"])
async def jd_analyze(req: JDAnalyzeRequest) -> JDAnalyzeResponse:
    try:
        result = analyze_jd(req.jd_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"jd/analyze failed: {e}", exc_info=True)
        raise HTTPException(status_code=502, detail="Job description analysis failed. Try again.")
    return JDAnalyzeResponse(**result)


# ── /jobs/search ──────────────────────────────────────────────

@app.post("/jobs/search", response_model=JobSearchResponse, tags=["Jobs"])
async def jobs_search(req: JobSearchRequest) -> JobSearchResponse:
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query is required.")

    resume_dict = req.resume_profile.model_dump() if req.resume_profile else None
    try:
        jobs = search_jobs(req.query, req.location, MAX_NUM_RESULTS)
        if resume_dict:
            ranked = []
            for r in _score_jobs(resume_dict["raw_text"], jobs, settings.MATCH_RERANK_TOP_K):
                job = jobs[r.job_index]
                job["matched_skills"], job["missing_skills"] = _skills(r, job, resume_dict)
                job.update(
                    match_score=r.match_score,
                    match_reason=r.reason,
                    embedding_similarity=r.embedding_similarity,
                    match_method=r.method,
                )
                ranked.append(job)
            jobs = ranked
        jobs = jobs[: req.num_results]
    except Exception as e:
        logger.error(f"jobs/search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Job search failed. Try again.")

    listings = [JobListing(**job) for job in jobs]
    return JobSearchResponse(
        jobs=listings,
        total_results=len(listings),
        query=req.query,
        location=req.location,
    )


# ── /jobs/match ───────────────────────────────────────────────

@app.post("/jobs/match", response_model=JobMatchResponse, tags=["Jobs"])
async def jobs_match(req: JobMatchRequest) -> JobMatchResponse:
    resume_dict = req.resume_profile.model_dump()
    job_dict = req.job.model_dump()

    try:
        [r] = _score_jobs(resume_dict["raw_text"], [job_dict], top_k=1)
    except Exception as e:
        logger.error(f"jobs/match failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Match scoring failed. Try again.")

    matched, missing = _skills(r, job_dict, resume_dict)
    return JobMatchResponse(
        match_score=r.match_score,
        reason=r.reason,
        embedding_similarity=r.embedding_similarity,
        llm_score=r.llm_score,
        method=r.method,
        embedder=r.embedder,
        matched_skills=matched,
        missing_skills=missing,
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error. Please try again."})
