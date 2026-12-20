# backend/routers/tracker.py
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func

from database import get_db
from middleware.auth import get_current_user

router = APIRouter()


class StatusUpdate(BaseModel):
    status: str


class NotesUpdate(BaseModel):
    notes: str


class InterviewCreate(BaseModel):
    application_id:   str
    scheduled_at:     Optional[str] = None
    format:           Optional[str] = None
    round:            int = 1
    location_or_link: Optional[str] = None
    interviewer:      Optional[str] = None
    duration_mins:    Optional[int] = None


VALID_STATUSES = ["saved", "applied", "interview", "offer", "rejected", "withdrawn"]


def _app_to_dict(a) -> dict:
    job = a.job
    return {
        "id":           str(a.id),
        "status":       a.status.value if hasattr(a.status, "value") else a.status,
        "applied_at":   a.applied_at.isoformat() if a.applied_at else None,
        "notes":        a.notes or "",
        "cover_letter": a.cover_letter or "",
        "created_at":   a.created_at.isoformat() if a.created_at else None,
        "updated_at":   a.updated_at.isoformat() if a.updated_at else None,
        "job": {
            "id":           str(job.id),
            "title":        job.title,
            "company":      job.company,
            "location":     job.location,
            "is_remote":    job.is_remote,
            "salary_min":   job.salary_min,
            "salary_max":   job.salary_max,
            "match_score":   job.match_score,
            "match_details": job.match_details,
            "apply_url":    job.apply_url,
            "source":       job.source.value if hasattr(job.source, "value") else job.source,
        } if job else {},
        "interviews": [
            {
                "id":               str(i.id),
                "round":            i.round,
                "format":           i.format,
                "scheduled_at":     i.scheduled_at.isoformat() if i.scheduled_at else None,
                "location_or_link": i.location_or_link,
                "interviewer":      i.interviewer,
                "outcome":          i.outcome,
                "thank_you_sent":   i.thank_you_sent,
            }
            for i in (a.interviews or [])
        ],
    }


# ── GET /tracker/applications ─────────────────────────────────
@router.get("/applications")
async def list_applications(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.job), selectinload(Application.interviews))
        .where(Application.user_id == user.id)
        .order_by(Application.updated_at.desc())
    )
    apps = result.scalars().all()
    return [_app_to_dict(a) for a in apps]


# ── PATCH /tracker/applications/{id}/status ───────────────────
@router.patch("/applications/{application_id}/status")
async def update_status(
    application_id: str,
    req: StatusUpdate,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application, ApplicationStatus
    if req.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Choose: {VALID_STATUSES}")

    result = await db.execute(
        select(Application).where(Application.id == application_id, Application.user_id == user.id)
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    app.status = req.status
    if req.status == "applied" and not app.applied_at:
        app.applied_at = datetime.utcnow()
    await db.commit()
    return {"message": f"Status updated to '{req.status}'."}


# ── PATCH /tracker/applications/{id}/notes ────────────────────
@router.patch("/applications/{application_id}/notes")
async def update_notes(
    application_id: str,
    req: NotesUpdate,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application
    result = await db.execute(
        select(Application).where(Application.id == application_id, Application.user_id == user.id)
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    app.notes = req.notes
    await db.commit()
    return {"message": "Notes updated."}


# ── DELETE /tracker/applications/{id} ────────────────────────
@router.delete("/applications/{application_id}")
async def delete_application(
    application_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application
    result = await db.execute(
        select(Application).where(Application.id == application_id, Application.user_id == user.id)
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    await db.delete(app)
    await db.commit()
    return {"message": "Application removed."}


# ── POST /tracker/interviews ──────────────────────────────────
@router.post("/interviews")
async def add_interview(
    req: InterviewCreate,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application, Interview
    result = await db.execute(
        select(Application).where(Application.id == req.application_id, Application.user_id == user.id)
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    scheduled = None
    if req.scheduled_at:
        try:
            from dateutil import parser as dp
            scheduled = dp.parse(req.scheduled_at)
        except Exception:
            pass

    interview = Interview(
        id               = uuid.uuid4(),
        application_id   = app.id,
        scheduled_at     = scheduled,
        format           = req.format,
        round            = req.round,
        location_or_link = req.location_or_link,
        interviewer      = req.interviewer,
        duration_mins    = req.duration_mins,
    )
    db.add(interview)

    if app.status not in ["interview", "offer"]:
        app.status = "interview"

    await db.commit()
    await db.refresh(interview)
    return {"message": "Interview logged.", "interview_id": str(interview.id)}


# ── GET /tracker/analytics ────────────────────────────────────
@router.get("/analytics")
async def get_analytics(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Application, Job
    from collections import Counter, defaultdict

    result = await db.execute(
        select(Application).where(Application.user_id == user.id)
    )
    apps = result.scalars().all()

    by_status = Counter(
        a.status.value if hasattr(a.status, "value") else a.status for a in apps
    )
    total     = len(apps)
    applied   = sum(by_status.get(s, 0) for s in ["applied", "interview", "offer", "rejected"])
    interviews= by_status.get("interview", 0)
    offers    = by_status.get("offer", 0)

    return {
        "total_tracked":   total,
        "by_status":       dict(by_status),
        "applied":         applied,
        "interviews":      interviews,
        "offers":          offers,
        "response_rate":   round(interviews / applied * 100, 1) if applied else 0,
        "offer_rate":      round(offers / interviews * 100, 1) if interviews else 0,
    }
