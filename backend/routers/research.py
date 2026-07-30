# backend/routers/research.py
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()

class ResearchRequest(BaseModel):
    company_name:    str
    job_title:       str = ""
    job_description: str = ""

@router.post("/full-report")
async def full_report(req: ResearchRequest, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await check_and_increment(user, OpCategory.RESEARCH, db)
    client = get_ai_client(user)
    report = await client.research_company(req.company_name, req.job_title, req.job_description)
    return {**report, "tier_info": get_tier_info(user)}
