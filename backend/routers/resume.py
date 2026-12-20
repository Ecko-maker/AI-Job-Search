# backend/routers/resume.py
from __future__ import annotations
import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from config import settings
from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.resume_parser import process_resume, extract_text
from services.ai.router import get_ai_client, get_tier_info
from tailoring.pipeline import TailoringError, tailor_resume_async
from features import require_experimental

router = APIRouter()


class TailorRequest(BaseModel):
    resume_id:       str
    job_description: str


class CoverLetterRequest(BaseModel):
    resume_id:       str
    job_description: str
    company_name:    str = ""
    job_title:       str = ""


class GapRequest(BaseModel):
    resume_id:       str
    job_description: str


class BulletRequest(BaseModel):
    bullets: list[str]


class RewriteRequest(BaseModel):
    resume_id:   str
    target_role: str = ""


class FormatRequest(BaseModel):
    resume_id: str


def _get_resume_or_404(resume_id: str, user_id: str, db):
    from models.models import Resume
    return select(Resume).where(
        Resume.id      == resume_id,
        Resume.user_id == user_id,
    )


# ── POST /resume/upload ───────────────────────────────────────
@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = file.filename.lower().split(".")[-1]
    if ext not in ["pdf", "docx"]:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max {settings.MAX_FILE_SIZE_MB}MB.")

    # Check rate limit
    await check_and_increment(user, OpCategory.RESUME, db)

    try:
        result = await process_resume(file_bytes, file.filename, user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Deactivate previous active resumes
    from models.models import Resume as ResumeModel
    await db.execute(
        update(ResumeModel)
        .where(ResumeModel.user_id == user.id)
        .values(is_active=False)
    )

    resume = ResumeModel(
        id          = uuid.uuid4(),
        user_id     = user.id,
        filename    = file.filename,
        raw_text    = result["raw_text"],
        parsed_json = result["parsed"],
        is_active   = True,
    )
    db.add(resume)
    await db.commit()
    await db.refresh(resume)

    return {
        "resume_id": str(resume.id),
        "filename":  resume.filename,
        "parsed":    result["parsed"],
        "tier_info": get_tier_info(user),
        "message":   "Résumé uploaded and parsed successfully.",
    }


# ── GET /resume/list ──────────────────────────────────────────
@router.get("/list")
async def list_resumes(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    result  = await db.execute(
        select(Resume)
        .where(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc())
    )
    resumes = result.scalars().all()
    return [
        {
            "id":        str(r.id),
            "filename":  r.filename,
            "is_active": r.is_active,
            "created_at":r.created_at.isoformat() if r.created_at else None,
        }
        for r in resumes
    ]


# ── GET /resume/{id} ──────────────────────────────────────────
@router.get("/{resume_id}")
async def get_resume(
    resume_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {
        "id":           str(resume.id),
        "filename":     resume.filename,
        "raw_text":     resume.raw_text,
        "parsed_json":  resume.parsed_json,
        "rewritten":    resume.rewritten_text,
        "is_active":    resume.is_active,
        "created_at":   resume.created_at.isoformat() if resume.created_at else None,
    }


# ── Checked tailoring ─────────────────────────────────────────
# Rewrite, tailor and bullet improvement all run through tailoring/:
# the LLM proposes lines citing source lines, the checker blocks any
# line with unsupported skills, titles, numbers or dates, and the
# response lists blocked lines with reasons. There is no unchecked path.

async def _load_resume(resume_id: str, user, db):
    from models.models import Resume
    result = await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    resume = result.scalar_one_or_none()
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


async def _checked_tailor(user, source_text: str, target_role: str = "", job_text: str = "") -> dict:
    client = get_ai_client(user)
    try:
        report = await tailor_resume_async(source_text, client.complete_json, target_role=target_role, job_text=job_text)
    except (TailoringError, ValueError) as e:
        raise HTTPException(status_code=502, detail=f"Tailoring failed: {e}")
    return {**report.to_dict(), "tier_info": get_tier_info(user)}


# ── POST /resume/rewrite ──────────────────────────────────────
@router.post("/rewrite")
async def rewrite_resume(
    req: RewriteRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    resume = await _load_resume(req.resume_id, user, db)
    await check_and_increment(user, OpCategory.RESUME, db)
    out = await _checked_tailor(user, resume.raw_text, target_role=req.target_role)
    await db.execute(update(Resume).where(Resume.id == resume.id).values(rewritten_text=out["final_text"]))
    await db.commit()
    return out


# ── POST /resume/tailor ───────────────────────────────────────
@router.post("/tailor")
async def tailor_resume(
    req: TailorRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    resume = await _load_resume(req.resume_id, user, db)
    await check_and_increment(user, OpCategory.RESUME, db)
    return await _checked_tailor(user, resume.raw_text, job_text=req.job_description)


# ── POST /resume/cover-letter ─────────────────────────────────
@router.post("/cover-letter", dependencies=[Depends(require_experimental)])  # experimental: unchecked, not evaluated
async def cover_letter(
    req: CoverLetterRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    result = await db.execute(
        select(Resume).where(Resume.id == req.resume_id, Resume.user_id == user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=404, detail="Resume not found.")

    await check_and_increment(user, OpCategory.RESUME, db)
    client = get_ai_client(user)
    letter = await client.generate_cover_letter(
        resume.raw_text, req.job_description, req.company_name, req.job_title
    )
    return {"cover_letter": letter, "tier_info": get_tier_info(user)}


# ── POST /resume/gap-analysis ─────────────────────────────────
@router.post("/gap-analysis", dependencies=[Depends(require_experimental)])  # experimental
async def gap_analysis(
    req: GapRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    result = await db.execute(
        select(Resume).where(Resume.id == req.resume_id, Resume.user_id == user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume or not resume.raw_text:
        raise HTTPException(status_code=404, detail="Resume not found.")

    await check_and_increment(user, OpCategory.RESUME, db)
    client = get_ai_client(user)
    gap    = await client.analyze_gap(resume.raw_text, req.job_description)
    return {"gap_analysis": gap, "tier_info": get_tier_info(user)}


# ── POST /resume/improve-bullets ──────────────────────────────
@router.post("/improve-bullets")
async def improve_bullets(
    req: BulletRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not req.bullets:
        raise HTTPException(status_code=400, detail="Provide at least one bullet.")
    await check_and_increment(user, OpCategory.RESUME, db)
    # The user's bullets are the source: improved wording may not add facts.
    source = "\n".join(b.strip() for b in req.bullets if b.strip())
    return await _checked_tailor(user, source, target_role="stronger, clearer résumé bullets")


# ── DELETE /resume/{id} ───────────────────────────────────────
@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: str,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.models import Resume
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    await db.delete(resume)
    await db.commit()
    return {"message": "Resume deleted."}
