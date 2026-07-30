# backend/routers/referrals.py
from __future__ import annotations
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()


class ReferralRequest(BaseModel):
    company: str
    role:    str


@router.post("/strategy")
async def find_strategy(
    req: ReferralRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.OTHER, db)
    client = get_ai_client(user)

    # get resume for context
    from models.models import Resume
    r = await db.execute(
        select(Resume).where(Resume.user_id == user.id, Resume.is_active == True)
    )
    resume = r.scalar_one_or_none()
    resume_text = resume.raw_text[:2000] if resume and resume.raw_text else ""

    result = await client.find_referral_strategy(req.company, req.role, resume_text)
    return {**result, "tier_info": get_tier_info(user)}
