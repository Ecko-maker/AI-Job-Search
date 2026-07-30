# backend/routers/alerts.py
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from database import get_db
from middleware.auth import get_current_user

router = APIRouter()


class AlertCreate(BaseModel):
    keywords:  str
    location:  str       = ""
    email:     EmailStr
    frequency: str       = "daily"


class AlertToggle(BaseModel):
    is_active: bool


@router.post("/create")
async def create_alert(
    req: AlertCreate,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import JobAlert
    alert = JobAlert(
        id        = uuid.uuid4(),
        user_id   = user.id,
        keywords  = req.keywords,
        location  = req.location,
        email     = req.email,
        frequency = req.frequency,
        is_active = True,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return {
        "id":          str(alert.id),
        "keywords":    alert.keywords,
        "location":    alert.location,
        "email":       alert.email,
        "frequency":   alert.frequency,
        "is_active":   alert.is_active,
        "last_run_at": None,
        "created_at":  alert.created_at.isoformat() if alert.created_at else None,
    }


@router.get("/list")
async def list_alerts(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import JobAlert
    result = await db.execute(
        select(JobAlert)
        .where(JobAlert.user_id == user.id)
        .order_by(JobAlert.created_at.desc())
    )
    alerts = result.scalars().all()
    return [
        {
            "id":          str(a.id),
            "keywords":    a.keywords,
            "location":    a.location,
            "email":       a.email,
            "frequency":   a.frequency,
            "is_active":   a.is_active,
            "last_run_at": a.last_run_at.isoformat() if a.last_run_at else None,
            "created_at":  a.created_at.isoformat() if a.created_at else None,
        }
        for a in alerts
    ]


@router.patch("/{alert_id}/toggle")
async def toggle_alert(
    alert_id: str,
    req: AlertToggle,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import JobAlert
    result = await db.execute(
        select(JobAlert).where(JobAlert.id == alert_id, JobAlert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_active = req.is_active
    await db.commit()
    return {"message": "Alert updated.", "is_active": req.is_active}


@router.delete("/{alert_id}")
async def delete_alert(
    alert_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import JobAlert
    result = await db.execute(
        select(JobAlert).where(JobAlert.id == alert_id, JobAlert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    await db.delete(alert)
    await db.commit()
    return {"message": "Alert deleted."}


@router.post("/{alert_id}/run")
async def run_alert_now(
    alert_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger an alert to run now — fetches jobs, scores them, sends email."""
    from models.models import JobAlert, Resume
    from services.job_fetcher import fetch_all_jobs
    from services.ai.router import get_ai_client
    import resend
    from config import settings

    result = await db.execute(
        select(JobAlert).where(JobAlert.id == alert_id, JobAlert.user_id == user.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")

    # Get active resume
    r = await db.execute(
        select(Resume).where(Resume.user_id == user.id, Resume.is_active == True)
    )
    resume = r.scalar_one_or_none()
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=400, detail="Upload a résumé first.")

    # Fetch + score jobs
    jobs      = await fetch_all_jobs(alert.keywords, alert.location or "")
    client    = get_ai_client(user)
    qualifying = []
    for job in jobs[:30]:  # cap at 30 to control cost
        try:
            score_result = await client.score_job_vs_resume(resume.raw_text, job.to_dict())
            job.ats_score = score_result.get("overall_score", 0)
            if (job.ats_score or 0) >= 90:
                qualifying.append(job)
        except Exception:
            pass

    qualifying.sort(key=lambda j: j.ats_score or 0, reverse=True)

    # Generate email summary
    summary = await client.generate_alert_email_summary(
        [j.to_dict() for j in qualifying[:10]], user.name or ""
    )

    # Build HTML email
    job_rows = "".join(
        f"""<tr>
          <td style="padding:12px 0;border-bottom:1px solid #f1f5f9">
            <strong>{j.title}</strong> at {j.company}<br>
            <small style="color:#64748b">{j.location} · ATS: {int(j.ats_score or 0)}%</small>
          </td>
          <td style="padding:12px 0;border-bottom:1px solid #f1f5f9;text-align:right">
            <a href="{j.apply_url}" style="background:#6366f1;color:white;padding:6px 14px;border-radius:6px;text-decoration:none;font-size:12px">Apply →</a>
          </td>
        </tr>"""
        for j in qualifying[:10]
    )

    html_body = f"""
    <div style="font-family:system-ui,sans-serif;max-width:600px;margin:0 auto;padding:24px">
      <h1 style="color:#1e293b;font-size:20px">🚀 Your Daily Job Matches</h1>
      <p style="color:#475569">{summary}</p>
      <p style="color:#64748b;font-size:14px">Found <strong>{len(qualifying)} jobs</strong> matching "{alert.keywords}" with ATS ≥ 90%</p>
      <table style="width:100%;border-collapse:collapse">
        {job_rows if job_rows else '<tr><td style="padding:20px;color:#94a3b8;text-align:center">No qualifying jobs found today. Check back tomorrow!</td></tr>'}
      </table>
      <p style="color:#94a3b8;font-size:12px;margin-top:24px">
        You're receiving this because you set up a job alert on Job Search Assistant.
      </p>
    </div>
    """

    # Send email via Resend
    if settings.RESEND_API_KEY:
        try:
            resend.api_key = settings.RESEND_API_KEY
            resend.Emails.send({
                "from":    f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM}>",
                "to":      [alert.email],
                "subject": f"🚀 {len(qualifying)} job matches for '{alert.keywords}'",
                "html":    html_body,
            })
        except Exception as e:
            pass  # Don't fail the request if email fails

    # Update last_run_at
    from sqlalchemy import update as sql_update
    await db.execute(
        sql_update(JobAlert).where(JobAlert.id == alert_id).values(last_run_at=datetime.utcnow())
    )
    await db.commit()

    return {
        "message":    f"Alert ran. Found {len(qualifying)} qualifying jobs.",
        "qualifying": len(qualifying),
        "sent_to":    alert.email,
    }
