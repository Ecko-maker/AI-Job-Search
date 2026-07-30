# backend/routers/auth.py
from __future__ import annotations
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from database import get_db
from middleware.auth import (
    create_access_token, hash_password,
    verify_password, get_current_user
)
from config import settings

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────

class SignUpRequest(BaseModel):
    email:    EmailStr
    password: str
    name:     Optional[str] = None


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class OAuthRequest(BaseModel):
    provider:    str      # "google" | "github"
    provider_id: str
    email:       EmailStr
    name:        Optional[str] = None
    avatar_url:  Optional[str] = None


class SetClaudeKeyRequest(BaseModel):
    claude_key: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user: dict


# ── Helpers ───────────────────────────────────────────────────

def _user_to_dict(user) -> dict:
    return {
        "id":         str(user.id),
        "email":      user.email,
        "name":       user.name,
        "avatar_url": user.avatar_url,
        "tier":       user.tier.value if hasattr(user.tier, "value") else user.tier,
        "has_own_key":bool(user.own_claude_key),
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


# ── POST /auth/signup ─────────────────────────────────────────
@router.post("/signup", response_model=TokenResponse)
async def signup(req: SignUpRequest, db: AsyncSession = Depends(get_db)):
    from models.user import User, UserTier

    # Check email not already used
    result = await db.execute(select(User).where(User.email == req.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered.")

    user = User(
        id              = uuid.uuid4(),
        email           = req.email,
        name            = req.name or req.email.split("@")[0],
        hashed_password = hash_password(req.password),
        tier            = UserTier.FREE,
        is_active       = True,
        is_verified     = False,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(str(user.id), user.email, user.tier.value)
    return TokenResponse(access_token=token, user=_user_to_dict(user))


# ── POST /auth/login ──────────────────────────────────────────
@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    from models.user import User

    result = await db.execute(select(User).where(User.email == req.email))
    user   = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    user.last_login_at = datetime.utcnow()
    await db.commit()

    token = create_access_token(str(user.id), user.email,
                                 user.tier.value if hasattr(user.tier,"value") else user.tier)
    return TokenResponse(access_token=token, user=_user_to_dict(user))


# ── POST /auth/oauth ──────────────────────────────────────────
@router.post("/oauth", response_model=TokenResponse)
async def oauth_login(req: OAuthRequest, db: AsyncSession = Depends(get_db)):
    """Called by Next.js Auth.js after successful OAuth login."""
    from models.user import User, UserTier

    # Look up by provider ID first
    if req.provider == "google":
        result = await db.execute(select(User).where(User.google_id == req.provider_id))
    else:
        result = await db.execute(select(User).where(User.github_id == req.provider_id))
    user = result.scalar_one_or_none()

    # Try by email
    if not user:
        result = await db.execute(select(User).where(User.email == req.email))
        user   = result.scalar_one_or_none()

    # Create new user
    if not user:
        user = User(
            id         = uuid.uuid4(),
            email      = req.email,
            name       = req.name,
            avatar_url = req.avatar_url,
            tier       = UserTier.FREE,
            is_active  = True,
            is_verified= True,   # OAuth email is pre-verified
        )
        if req.provider == "google": user.google_id = req.provider_id
        if req.provider == "github": user.github_id = req.provider_id
        db.add(user)
    else:
        # Update provider ID and avatar
        if req.provider == "google" and not user.google_id:
            user.google_id = req.provider_id
        if req.provider == "github" and not user.github_id:
            user.github_id = req.provider_id
        if req.avatar_url: user.avatar_url = req.avatar_url
        user.last_login_at = datetime.utcnow()

    await db.commit()
    await db.refresh(user)

    token = create_access_token(str(user.id), user.email,
                                 user.tier.value if hasattr(user.tier,"value") else user.tier)
    return TokenResponse(access_token=token, user=_user_to_dict(user))


# ── GET /auth/me ──────────────────────────────────────────────
@router.get("/me")
async def get_me(user=Depends(get_current_user)):
    from middleware.rate_limit import get_quota_info
    return {
        **_user_to_dict(user),
        "quota": get_quota_info(user),
    }


# ── POST /auth/set-claude-key ─────────────────────────────────
@router.post("/set-claude-key")
async def set_claude_key(
    req: SetClaudeKeyRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """User adds their own Claude key — activates Mode 3 (own_key tier)."""
    from models.user import User, UserTier
    from services.ai.claude import ClaudeClient

    if not req.claude_key.strip().startswith("sk-ant"):
        raise HTTPException(status_code=400, detail="Invalid Claude API key format.")

    # Verify the key works
    client = ClaudeClient(api_key=req.claude_key.strip())
    ok, msg = await client.verify_key()
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    # Save key and upgrade tier
    from sqlalchemy import update
    await db.execute(
        update(User).where(User.id == user.id).values(
            own_claude_key = req.claude_key.strip(),
            tier           = UserTier.OWN_KEY,
        )
    )
    await db.commit()

    return {"message": "✅ Claude key saved. You now have unlimited access.", "tier": "own_key"}


# ── DELETE /auth/remove-claude-key ───────────────────────────
@router.delete("/remove-claude-key")
async def remove_claude_key(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from models.user import User, UserTier
    from sqlalchemy import update
    await db.execute(
        update(User).where(User.id == user.id).values(
            own_claude_key = None,
            tier           = UserTier.FREE,
        )
    )
    await db.commit()
    return {"message": "Claude key removed. Switched back to free tier.", "tier": "free"}


# ── POST /auth/upgrade-premium ────────────────────────────────
@router.post("/upgrade-premium")
async def upgrade_to_premium(
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upgrade user to premium (uses your Claude key). Add Stripe here later."""
    from models.user import User, UserTier
    from sqlalchemy import update

    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Premium tier not configured. Contact support."
        )

    await db.execute(
        update(User).where(User.id == user.id).values(tier=UserTier.PREMIUM)
    )
    await db.commit()
    return {"message": "✅ Upgraded to Premium. Enjoy Claude AI!", "tier": "premium"}
