# backend/routers/jobs.py
from __future__ import annotations
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import httpx, re

from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from config import settings
from services.job_fetcher import fetch_all_jobs
from services.ai.router import get_tier_info
from services.matcher import apply_result, score_jobs

router = APIRouter()


class SearchRequest(BaseModel):
    keywords:        str
    location:        str       = ""
    include_sources: list[str] = []
    resume_id:       Optional[str] = None


class ManualJobRequest(BaseModel):
    url:       str
    resume_id: Optional[str] = None


class SaveJobRequest(BaseModel):
    job_id:    str
    resume_id: Optional[str] = None


class StatusUpdateRequest(BaseModel):
    status: str


# ── helpers ───────────────────────────────────────────────────

async def _get_active_resume(user, resume_id, db):
    from models.models import Resume
    if resume_id:
        r = await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    else:
        r = await db.execute(select(Resume).where(Resume.user_id == user.id, Resume.is_active == True))
    return r.scalar_one_or_none()


async def _save_job(job_dict: dict, user, db) -> str:
    from models.models import Job, JobSource
    existing = await db.execute(
        select(Job).where(Job.user_id == user.id, Job.apply_url == job_dict.get("apply_url",""))
    )
    ex = existing.scalar_one_or_none()
    if ex:
        await db.execute(
            update(Job).where(Job.id == ex.id).values(
                match_score=job_dict.get("match_score"),
                match_details=job_dict.get("match_details"),
            )
        )
        await db.commit()
        return str(ex.id)

    job = Job(
        id              = uuid.uuid4(),
        user_id         = user.id,
        external_id     = job_dict.get("external_id",""),
        source          = job_dict.get("source","manual"),
        title           = job_dict.get("title",""),
        company         = job_dict.get("company",""),
        location        = job_dict.get("location",""),
        is_remote       = job_dict.get("is_remote", False),
        job_type        = job_dict.get("job_type","full-time"),
        salary_min      = job_dict.get("salary_min"),
        salary_max      = job_dict.get("salary_max"),
        salary_currency = job_dict.get("salary_currency","USD"),
        description     = job_dict.get("description","")[:5000],
        apply_url       = job_dict.get("apply_url",""),
        match_score     = job_dict.get("match_score"),
        match_details   = job_dict.get("match_details"),
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return str(job.id)


# ── POST /jobs/search ─────────────────────────────────────────
@router.post("/search")
async def search_jobs(
    req: SearchRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    resume = await _get_active_resume(user, req.resume_id, db)
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=400, detail="Upload a résumé first.")

    # Fetch from all sources
    jobs = await fetch_all_jobs(req.keywords, req.location)
    if not jobs:
        return {"total_fetched": 0, "scored": 0, "jobs": []}

    # Rank by embedding similarity, LLM-rerank the top K (score + reason each)
    await check_and_increment(user, OpCategory.JOB, db)
    job_dicts = [j.to_dict() for j in jobs]
    results   = await score_jobs(user, resume.raw_text, job_dicts)

    # Save the scored jobs (best first) to DB; unscored ones aren't returned
    saved = []
    for r in results:
        if r.match_score is None:
            continue
        job_dict       = apply_result(job_dicts[r.job_index], r)
        job_dict["id"] = await _save_job(job_dict, user, db)
        saved.append(job_dict)

    return {
        "total_fetched": len(jobs),
        "scored":        len(saved),
        "rerank_top_k":  settings.MATCH_RERANK_TOP_K,
        "jobs":          saved,
        "tier_info":     get_tier_info(user),
    }


# ── POST /jobs/manual ─────────────────────────────────────────
@router.post("/manual")
async def score_manual_job(
    req: ManualJobRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    resume = await _get_active_resume(user, req.resume_id, db)
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=400, detail="Upload a résumé first.")

    # Fetch page content
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
            r   = await c.get(req.url, headers={"User-Agent": "Mozilla/5.0"})
            raw = re.sub(r"<[^>]+>", " ", r.text)[:8000]
    except Exception:
        raw = ""

    job_dict = {
        "title": "Manual Import", "company": "", "location": "",
        "is_remote": False, "job_type": "full-time",
        "description": raw, "apply_url": req.url, "source": "manual",
        "external_id": req.url,
    }

    await check_and_increment(user, OpCategory.JOB, db)
    [result] = await score_jobs(user, resume.raw_text, [job_dict], top_k=1)
    apply_result(job_dict, result)
    job_dict["id"] = await _save_job(job_dict, user, db)

    return {**job_dict, "tier_info": get_tier_info(user)}


# ── GET /jobs/list ────────────────────────────────────────────
@router.get("/list")
async def list_jobs(
    min_score: float = 0,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Job
    result = await db.execute(
        select(Job)
        .where(Job.user_id == user.id, Job.match_score >= min_score)
        .order_by(Job.match_score.desc())
    )
    jobs = result.scalars().all()
    return [
        {
            "id":           str(j.id),
            "title":        j.title,
            "company":      j.company,
            "location":     j.location,
            "is_remote":    j.is_remote,
            "salary_min":   j.salary_min,
            "salary_max":   j.salary_max,
            "match_score":   j.match_score,
            "match_details": j.match_details,
            "apply_url":    j.apply_url,
            "source":       j.source,
            "posted_at":    j.posted_at.isoformat() if j.posted_at else None,
        }
        for j in jobs
    ]


# ── POST /jobs/save ───────────────────────────────────────────
@router.post("/save")
async def save_to_tracker(
    req: SaveJobRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Job, Application, ApplicationStatus
    job = await db.execute(select(Job).where(Job.id == req.job_id, Job.user_id == user.id))
    job = job.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    existing = await db.execute(
        select(Application).where(Application.job_id == job.id, Application.user_id == user.id)
    )
    if existing.scalar_one_or_none():
        return {"message": "Already in tracker.", "already_exists": True}

    app = Application(
        id        = uuid.uuid4(),
        user_id   = user.id,
        job_id    = job.id,
        resume_id = req.resume_id,
        status    = ApplicationStatus.SAVED,
    )
    db.add(app)
    await db.commit()
    await db.refresh(app)
    return {"message": "Saved to tracker.", "application_id": str(app.id)}
