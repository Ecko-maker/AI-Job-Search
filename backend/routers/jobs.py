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
from services.job_fetcher import fetch_all_jobs
from services.ai.router import get_ai_client, get_tier_info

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
                ats_score=job_dict.get("ats_score"),
                ats_breakdown=job_dict.get("ats_breakdown"),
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
        ats_score       = job_dict.get("ats_score"),
        ats_breakdown   = job_dict.get("ats_breakdown"),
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
        return {"total_fetched": 0, "qualifying": 0, "jobs": []}

    # Score each job vs resume
    await check_and_increment(user, OpCategory.JOB, db)
    client     = get_ai_client(user)
    qualifying = []

    for job in jobs:
        try:
            result            = await client.score_job_vs_resume(resume.raw_text, job.to_dict())
            job.ats_score     = result.get("overall_score", 0)
            job.ats_breakdown = result
            if (job.ats_score or 0) >= 90:
                qualifying.append(job)
        except Exception:
            job.ats_score = 0

    qualifying.sort(key=lambda j: j.ats_score or 0, reverse=True)

    # Save qualifying jobs to DB
    saved = []
    for job in qualifying:
        job_dict       = job.to_dict()
        job_dict["id"] = await _save_job(job_dict, user, db)
        saved.append(job_dict)

    return {
        "total_fetched": len(jobs),
        "qualifying":    len(qualifying),
        "min_score":     90,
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
    client    = get_ai_client(user)
    result    = await client.score_job_vs_resume(resume.raw_text, job_dict)
    job_dict["ats_score"]     = result.get("overall_score", 0)
    job_dict["ats_breakdown"] = result
    job_dict["id"]            = await _save_job(job_dict, user, db)

    return {
        **job_dict,
        "qualifies": (job_dict["ats_score"] or 0) >= 90,
        "tier_info": get_tier_info(user),
    }


# ── GET /jobs/list ────────────────────────────────────────────
@router.get("/list")
async def list_jobs(
    min_score: float = 90,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Job
    result = await db.execute(
        select(Job)
        .where(Job.user_id == user.id, Job.ats_score >= min_score)
        .order_by(Job.ats_score.desc())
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
            "ats_score":    j.ats_score,
            "ats_breakdown":j.ats_breakdown,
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
