# backend/middleware/rate_limit.py
# ─────────────────────────────────────────────────────────────
# Rate limiting per user per tier.
# Free:    strict limits (shared Gemini key)
# Premium: generous limits (your Claude key — costs you money)
# Own Key: no limits (their key, their bill)
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from config import settings


# ── Operation categories ──────────────────────────────────────
class OpCategory:
    RESUME    = "resume"
    JOB       = "job"
    INTERVIEW = "interview"
    RESEARCH  = "research"
    OTHER     = "other"


# ── Daily limits per tier ─────────────────────────────────────
FREE_LIMITS = {
    OpCategory.RESUME:    5,
    OpCategory.JOB:       10,
    OpCategory.INTERVIEW: 3,
    OpCategory.RESEARCH:  3,
    OpCategory.OTHER:     5,
}

PREMIUM_LIMITS = {
    OpCategory.RESUME:    settings.PREMIUM_DAILY_RESUME_OPS,
    OpCategory.JOB:       settings.PREMIUM_DAILY_JOB_SCORING,
    OpCategory.INTERVIEW: settings.PREMIUM_DAILY_INTERVIEW,
    OpCategory.RESEARCH:  settings.PREMIUM_DAILY_RESEARCH,
    OpCategory.OTHER:     settings.PREMIUM_DAILY_OTHER,
}

# Own key users have no limits
OWN_KEY_LIMITS = {k: 99999 for k in FREE_LIMITS}

TIER_LIMITS = {
    "free":    FREE_LIMITS,
    "premium": PREMIUM_LIMITS,
    "own_key": OWN_KEY_LIMITS,
}

# Map category to user model field name
CATEGORY_FIELD = {
    OpCategory.RESUME:    "daily_resume_ops",
    OpCategory.JOB:       "daily_job_scoring",
    OpCategory.INTERVIEW: "daily_interview_ops",
    OpCategory.RESEARCH:  "daily_research_ops",
    OpCategory.OTHER:     "daily_other_ops",
}


async def check_and_increment(
    user,
    category: str,
    db: AsyncSession,
) -> dict:
    """
    Check if user has remaining daily quota for this category.
    If yes, increment the counter and return quota info.
    If no, raise 429 Too Many Requests.
    """
    from models.user import User

    # Reset counters if it's a new day
    now = datetime.utcnow()
    if not user.usage_reset_at or user.usage_reset_at.date() < now.date():
        await db.execute(
            update(User)
            .where(User.id == user.id)
            .values(
                daily_resume_ops=0,
                daily_job_scoring=0,
                daily_interview_ops=0,
                daily_research_ops=0,
                daily_other_ops=0,
                usage_reset_at=now,
            )
        )
        await db.commit()
        await db.refresh(user)

    tier      = user.tier.value if hasattr(user.tier, "value") else user.tier
    limits    = TIER_LIMITS.get(tier, FREE_LIMITS)
    limit     = limits.get(category, 5)
    field     = CATEGORY_FIELD.get(category, "daily_other_ops")
    current   = getattr(user, field, 0)

    if current >= limit:
        tier_label = {
            "free":    "Free tier",
            "premium": "Premium tier",
            "own_key": "Own key tier",
        }.get(tier, "Your tier")

        upgrade_hint = ""
        if tier == "free":
            upgrade_hint = " Switch to Premium for higher limits, or add your own Claude key for unlimited access."
        elif tier == "premium":
            upgrade_hint = " Add your own Claude API key for unlimited access."

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "message": f"Daily limit reached for {category} operations. {tier_label}: {limit}/day.{upgrade_hint}",
                "limit":   limit,
                "used":    current,
                "tier":    tier,
                "resets":  "midnight UTC",
            },
        )

    # Increment counter
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(**{field: current + 1})
    )
    await db.commit()

    return {
        "used":      current + 1,
        "limit":     limit,
        "remaining": limit - current - 1,
        "tier":      tier,
    }


def get_quota_info(user) -> dict:
    """Return full quota status for a user (for the dashboard)."""
    tier   = user.tier.value if hasattr(user.tier, "value") else user.tier
    limits = TIER_LIMITS.get(tier, FREE_LIMITS)

    return {
        "tier": tier,
        "quotas": {
            cat: {
                "used":      getattr(user, CATEGORY_FIELD[cat], 0),
                "limit":     limits[cat],
                "remaining": max(0, limits[cat] - getattr(user, CATEGORY_FIELD[cat], 0)),
            }
            for cat in CATEGORY_FIELD
        },
        "resets_at": "midnight UTC",
    }
