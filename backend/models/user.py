# backend/models/user.py
from __future__ import annotations
import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class UserTier(str, enum.Enum):
    FREE      = "free"       # Mode 1 — Gemini
    PREMIUM   = "premium"    # Mode 2 — Claude on your key
    OWN_KEY   = "own_key"    # Mode 3 — user's own Claude key


class User(Base):
    __tablename__ = "users"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email           = Column(String(255), unique=True, nullable=False, index=True)
    name            = Column(String(255), nullable=True)
    avatar_url      = Column(String(512), nullable=True)
    hashed_password = Column(String(255), nullable=True)   # null if OAuth only

    # ── Auth providers ────────────────────────────────────────
    google_id       = Column(String(255), unique=True, nullable=True)
    github_id       = Column(String(255), unique=True, nullable=True)

    # ── AI tier ───────────────────────────────────────────────
    tier            = Column(Enum(UserTier), default=UserTier.FREE, nullable=False)
    own_claude_key  = Column(Text, nullable=True)   # encrypted in production

    # ── Daily usage counters (reset daily via cron) ───────────
    daily_resume_ops    = Column(Integer, default=0)
    daily_job_scoring   = Column(Integer, default=0)
    daily_interview_ops = Column(Integer, default=0)
    daily_research_ops  = Column(Integer, default=0)
    daily_other_ops     = Column(Integer, default=0)
    usage_reset_at      = Column(DateTime, nullable=True)

    # ── Account status ────────────────────────────────────────
    is_active       = Column(Boolean, default=True)
    is_verified     = Column(Boolean, default=False)
    created_at      = Column(DateTime, server_default=func.now())
    updated_at      = Column(DateTime, server_default=func.now(), onupdate=func.now())
    last_login_at   = Column(DateTime, nullable=True)

    # ── Relationships ─────────────────────────────────────────
    resumes         = relationship("Resume",      back_populates="user", cascade="all, delete-orphan")
    applications    = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    job_alerts      = relationship("JobAlert",    back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User {self.email} tier={self.tier}>"
