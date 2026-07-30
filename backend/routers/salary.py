# backend/routers/salary.py
from __future__ import annotations
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()

class SalaryRequest(BaseModel):
    offer_text:       str
    job_title:        str = ""
    location:         str = ""
    experience_years: int = 0

@router.post("/analyze")
async def analyze(req: SalaryRequest, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await check_and_increment(user, OpCategory.OTHER, db)
    client = get_ai_client(user)
    result = await client.analyze_salary_offer(req.offer_text, req.job_title, req.location, req.experience_years)
    return {**result, "tier_info": get_tier_info(user)}
