# backend/routers/cold_email.py
from __future__ import annotations
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()


class ColdEmailRequest(BaseModel):
    company:      str
    role:         str
    manager_name: str = ""
    notes:        str = ""


@router.post("/generate")
async def generate(
    req: ColdEmailRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.OTHER, db)
    client = get_ai_client(user)

    # get active resume for context
    from sqlalchemy import select
    from models.models import Resume
    r = await db.execute(
        select(Resume).where(Resume.user_id == user.id, Resume.is_active == True)
    )
    resume = r.scalar_one_or_none()
    resume_text = resume.raw_text[:2000] if resume and resume.raw_text else ""

    emails = await client.generate_cold_emails(
        resume_text, req.company, req.role, req.manager_name, req.notes
    )
    return {"emails": emails, "tier_info": get_tier_info(user)}
