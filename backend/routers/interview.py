# backend/routers/interview.py
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from middleware.auth import get_current_user
from middleware.rate_limit import check_and_increment, OpCategory
from services.ai.router import get_ai_client, get_tier_info

router = APIRouter()


class PrepPackRequest(BaseModel):
    job_description:  str
    job_title:        str = ""
    company_name:     str = ""
    resume_id:        Optional[str] = None
    interview_round:  int = 1


class QuestionsRequest(BaseModel):
    job_description: str
    job_title:       str = ""
    company_name:    str = ""
    resume_id:       Optional[str] = None


class StarAnswersRequest(BaseModel):
    questions:  list[str]
    resume_id:  Optional[str] = None


class MockEvalRequest(BaseModel):
    question:         str
    candidate_answer: str
    resume_id:        Optional[str] = None
    job_description:  str = ""


class AskQuestionsRequest(BaseModel):
    job_description: str
    job_title:       str = ""
    company_name:    str = ""
    interview_round: int = 1


class ThankYouRequest(BaseModel):
    interviewer_name:  str
    interviewer_title: str = ""
    company:           str = ""
    role:              str = ""
    topics_discussed:  str = ""
    what_you_liked:    str = ""
    strongest_point:   str = ""
    resume_id:         Optional[str] = None


async def _get_resume_text(user, resume_id, db) -> str:
    from models.models import Resume
    if resume_id:
        r = await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    else:
        r = await db.execute(select(Resume).where(Resume.user_id == user.id, Resume.is_active == True))
    resume = r.scalar_one_or_none()
    return resume.raw_text if resume and resume.raw_text else ""


# ── POST /interview/prep-pack ─────────────────────────────────
@router.post("/prep-pack")
async def prep_pack(
    req: PrepPackRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    resume_text = await _get_resume_text(user, req.resume_id, db)
    client      = get_ai_client(user)

    questions   = await client.generate_interview_questions(
        resume_text, req.job_description, req.job_title, req.company_name
    )
    behavioral_qs = [q["question"] for q in questions.get("behavioral", [])]
    star_answers  = await client.generate_star_answers(resume_text, behavioral_qs) if behavioral_qs else []
    ask_questions = await client.generate_questions_to_ask(
        req.job_description, req.job_title, req.company_name, req.interview_round
    )

    # Talking points (quick call)
    try:
        talking_points = await client.call_json(
            "List 5 key interview talking points. Return ONLY a JSON array of strings.",
            f"RÉSUMÉ:\n{resume_text[:3000]}\nJOB:\n{req.job_description[:2000]}",
        ) if hasattr(client, "call_json") else []
        if not isinstance(talking_points, list): talking_points = []
    except Exception:
        talking_points = []

    return {
        "questions":       questions,
        "star_answers":    star_answers,
        "ask_questions":   ask_questions,
        "talking_points":  talking_points,
        "tier_info":       get_tier_info(user),
    }


# ── POST /interview/questions ─────────────────────────────────
@router.post("/questions")
async def get_questions(
    req: QuestionsRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    resume_text = await _get_resume_text(user, req.resume_id, db)
    client      = get_ai_client(user)
    questions   = await client.generate_interview_questions(
        resume_text, req.job_description, req.job_title, req.company_name
    )
    return {"questions": questions, "tier_info": get_tier_info(user)}


# ── POST /interview/star-answers ──────────────────────────────
@router.post("/star-answers")
async def star_answers(
    req: StarAnswersRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not req.questions:
        raise HTTPException(status_code=400, detail="Provide at least one question.")
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    resume_text = await _get_resume_text(user, req.resume_id, db)
    client      = get_ai_client(user)
    answers     = await client.generate_star_answers(resume_text, req.questions[:10])
    return {"answers": answers, "tier_info": get_tier_info(user)}


# ── POST /interview/mock-evaluate ────────────────────────────
@router.post("/mock-evaluate")
async def mock_evaluate(
    req: MockEvalRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    resume_text = await _get_resume_text(user, req.resume_id, db)
    client      = get_ai_client(user)
    feedback    = await client.evaluate_mock_answer(
        req.question, req.candidate_answer, resume_text, req.job_description
    )
    return {"feedback": feedback, "tier_info": get_tier_info(user)}


# ── POST /interview/ask-questions ─────────────────────────────
@router.post("/ask-questions")
async def ask_questions(req: AskQuestionsRequest, user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    client    = get_ai_client(user)
    questions = await client.generate_questions_to_ask(
        req.job_description, req.job_title, req.company_name, req.interview_round
    )
    return {"questions": questions, "tier_info": get_tier_info(user)}


# ── POST /interview/thank-you ─────────────────────────────────
@router.post("/thank-you")
async def thank_you_letter(
    req: ThankYouRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_and_increment(user, OpCategory.INTERVIEW, db)
    resume_text = await _get_resume_text(user, req.resume_id, db)
    client      = get_ai_client(user)

    context = (
        f"Interviewer: {req.interviewer_name}, {req.interviewer_title}\n"
        f"Company: {req.company}\nRole: {req.role}\n"
        f"Topics discussed: {req.topics_discussed}\n"
        f"What candidate liked: {req.what_you_liked}\n"
        f"Strongest point: {req.strongest_point}\n"
        f"Résumé summary: {resume_text[:1500]}"
    )

    # Generate 3 versions concurrently
    import asyncio

    async def make(tone: str, instruction: str) -> str:
        return await client.call(instruction, context)

    formal, warm, followup = await asyncio.gather(
        make("formal",
             "Write a formal thank-you email after a job interview. Under 200 words. "
             "Reference specific topics discussed. Reinforce one key strength. Return ONLY the email body."),
        make("warm",
             "Write a warm, friendly thank-you email after a job interview. Under 200 words. "
             "Conversational but professional. Show genuine enthusiasm. Return ONLY the email body."),
        make("followup",
             "Write a polite follow-up email to send 5 days after an interview with no response. "
             "Under 150 words. Not pushy. Reiterate interest. Ask for update. Return ONLY the email body."),
    )

    subject_lines = [
        f"Thank you — {req.role} interview at {req.company}",
        f"Great speaking with you, {req.interviewer_name.split()[0] if req.interviewer_name else 'today'}",
        f"Following up on my {req.role} interview",
    ]

    return {
        "formal":        formal,
        "warm":          warm,
        "followup":      followup,
        "subject_lines": subject_lines,
        "tier_info":     get_tier_info(user),
    }
