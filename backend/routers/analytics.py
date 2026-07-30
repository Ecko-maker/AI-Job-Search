# backend/routers/analytics.py
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from middleware.auth import get_current_user

router = APIRouter()


@router.get("/summary")
async def summary(user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application, Job
    apps = (await db.execute(select(Application).where(Application.user_id == user.id))).scalars().all()
    by_status = Counter(a.status.value if hasattr(a.status,"value") else a.status for a in apps)
    total     = len(apps)
    applied   = sum(by_status.get(s,0) for s in ["applied","interview","offer","rejected"])
    interviews= by_status.get("interview",0)
    offers    = by_status.get("offer",0)

    avg_ats_row = await db.execute(
        select(func.avg(Job.ats_score))
        .join(Application, Job.id == Application.job_id)
        .where(Application.user_id == user.id)
    )
    avg_ats = round(avg_ats_row.scalar() or 0, 1)
    total_fetched = (await db.execute(select(func.count(Job.id)).where(Job.user_id == user.id))).scalar() or 0

    return {
        "total_tracked":   total,
        "total_fetched":   total_fetched,
        "by_status":       dict(by_status),
        "applied":         applied,
        "interviews":      interviews,
        "offers":          offers,
        "rejected":        by_status.get("rejected",0),
        "response_rate":   round(interviews/applied*100,1) if applied else 0,
        "offer_rate":      round(offers/interviews*100,1) if interviews else 0,
        "avg_ats_score":   avg_ats,
    }


@router.get("/over-time")
async def over_time(weeks: int = 12, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application
    cutoff = datetime.utcnow() - timedelta(weeks=weeks)
    apps   = (await db.execute(
        select(Application).where(Application.user_id == user.id, Application.created_at >= cutoff)
    )).scalars().all()
    buckets: dict[str,int] = defaultdict(int)
    for a in apps:
        if a.created_at:
            buckets[a.created_at.strftime("%Y-W%V")] += 1
    result = []
    for i in range(weeks):
        dt    = datetime.utcnow() - timedelta(weeks=weeks-i-1)
        label = dt.strftime("%Y-W%V")
        result.append({"week": label, "count": buckets.get(label,0)})
    return result


@router.get("/top-skills")
async def top_skills(limit: int = 20, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application, Job
    import json
    jobs = (await db.execute(
        select(Job.ats_breakdown)
        .join(Application, Job.id == Application.job_id)
        .where(Application.user_id == user.id, Job.ats_breakdown.isnot(None))
    )).all()
    counter: Counter = Counter()
    for (raw,) in jobs:
        try:
            data    = raw if isinstance(raw, dict) else json.loads(raw)
            matched = data.get("breakdown",{}).get("keyword_match",{}).get("matched",[])
            missing = data.get("breakdown",{}).get("keyword_match",{}).get("missing",[])
            for s in matched + missing:
                if s: counter[s.lower()] += 1
        except Exception:
            continue
    return [{"skill": s, "count": c} for s,c in counter.most_common(limit)]


@router.get("/skills-gap")
async def skills_gap(limit: int = 15, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application, Job
    import json
    jobs = (await db.execute(
        select(Job.ats_breakdown)
        .join(Application, Job.id == Application.job_id)
        .where(Application.user_id == user.id, Job.ats_breakdown.isnot(None))
    )).all()
    counter: Counter = Counter()
    for (raw,) in jobs:
        try:
            data    = raw if isinstance(raw, dict) else json.loads(raw)
            missing = data.get("breakdown",{}).get("keyword_match",{}).get("missing",[])
            for s in missing:
                if s: counter[s.lower()] += 1
        except Exception:
            continue
    return [{"skill": s, "frequency": c} for s,c in counter.most_common(limit)]


@router.get("/funnel")
async def funnel(user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application
    apps  = (await db.execute(select(Application).where(Application.user_id == user.id))).scalars().all()
    total = len(apps)
    by_s  = Counter(a.status.value if hasattr(a.status,"value") else a.status for a in apps)
    saved = by_s.get("saved",0)
    applied = sum(by_s.get(s,0) for s in ["applied","interview","offer","rejected"])
    interviews = by_s.get("interview",0)
    offers     = by_s.get("offer",0)
    return [
        {"stage":"Saved",     "count":saved,      "pct":100},
        {"stage":"Applied",   "count":applied,    "pct":round(applied/max(total,1)*100)},
        {"stage":"Interview", "count":interviews, "pct":round(interviews/max(total,1)*100)},
        {"stage":"Offer",     "count":offers,     "pct":round(offers/max(total,1)*100)},
    ]


@router.get("/sources")
async def sources(user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from models.models import Application, Job
    rows = (await db.execute(
        select(Job.source, func.count(Application.id))
        .join(Application, Job.id == Application.job_id)
        .where(Application.user_id == user.id)
        .group_by(Job.source)
    )).all()
    return [{"source": str(src), "count": int(cnt)} for src,cnt in rows]


@router.get("/all")
async def all_analytics(user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Single endpoint — loads entire analytics dashboard in one call."""
    return {
        "summary":    await summary(user, db),
        "over_time":  await over_time(12, user, db),
        "top_skills": await top_skills(20, user, db),
        "skills_gap": await skills_gap(15, user, db),
        "funnel":     await funnel(user, db),
        "sources":    await sources(user, db),
    }
