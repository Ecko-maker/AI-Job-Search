# backend/routers/linkedin.py
from __future__ import annotations
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()

class LinkedInRequest(BaseModel):
    profile_text: str
    target_role:  str = ""

@router.post("/optimize")
async def optimize(req: LinkedInRequest, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await check_and_increment(user, OpCategory.OTHER, db)
    client = get_ai_client(user)
    result = await client.optimize_linkedin(req.profile_text, req.target_role)
    return {**result, "tier_info": get_tier_info(user)}
