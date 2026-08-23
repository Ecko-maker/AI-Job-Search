# backend/models/models.py
# ─────────────────────────────────────────────────────────────
# Resume, Job, Application, Interview, and JobAlert models.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import enum
import uuid
from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


# ── Resume ───────────────────────────────────────────────────
class Resume(Base):
    __tablename__ = "resumes"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filename        = Column(String(255), nullable=False)
    file_url        = Column(String(512), nullable=True)    # Supabase storage URL
    raw_text        = Column(Text, nullable=True)
    parsed_json     = Column(Text, nullable=True)           # JSON string
    ats_score       = Column(Float, nullable=True)
    ats_breakdown   = Column(Text, nullable=True)           # JSON string
    rewritten_text  = Column(Text, nullable=True)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime, server_default=func.now())
    updated_at      = Column(DateTime, server_default=func.now(), onupdate=func.now())

    user            = relationship("User", back_populates="resumes")
    applications    = relationship("Application", back_populates="resume")


# ── Job ──────────────────────────────────────────────────────
class JobSource(str, enum.Enum):
    REMOTEOK        = "remoteok"
    WWR             = "weworkremotely"
    ADZUNA          = "adzuna"
    THEMUSE         = "themuse"
    MANUAL          = "manual"


class Job(Base):
    __tablename__ = "jobs"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    external_id     = Column(String(255), nullable=True)
    source          = Column(Enum(JobSource), default=JobSource.MANUAL)
    title           = Column(String(255), nullable=False)
    company         = Column(String(255), nullable=False)
    location        = Column(String(255), nullable=True)
    is_remote       = Column(Boolean, default=False)
    job_type        = Column(String(50), nullable=True)
    salary_min      = Column(Integer, nullable=True)
    salary_max      = Column(Integer, nullable=True)
    salary_currency = Column(String(10), default="USD")
    description     = Column(Text, nullable=True)
    apply_url       = Column(String(1024), nullable=False)
    posted_at       = Column(DateTime, nullable=True)
    ats_score       = Column(Float, nullable=True)
    ats_breakdown   = Column(Text, nullable=True)
    fetched_at      = Column(DateTime, server_default=func.now())

    applications    = relationship("Application", back_populates="job")


# ── Application ──────────────────────────────────────────────
class ApplicationStatus(str, enum.Enum):
    SAVED       = "saved"
    APPLIED     = "applied"
    INTERVIEW   = "interview"
    OFFER       = "offer"
    REJECTED    = "rejected"
    WITHDRAWN   = "withdrawn"


class Application(Base):
    __tablename__ = "applications"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    job_id          = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    resume_id       = Column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=True)
    status          = Column(Enum(ApplicationStatus), default=ApplicationStatus.SAVED)
    applied_at      = Column(DateTime, nullable=True)
    notes           = Column(Text, nullable=True)
    cover_letter    = Column(Text, nullable=True)
    tailored_resume = Column(Text, nullable=True)
    created_at      = Column(DateTime, server_default=func.now())
    updated_at      = Column(DateTime, server_default=func.now(), onupdate=func.now())

    user            = relationship("User", back_populates="applications")
    job             = relationship("Job",  back_populates="applications")
    resume          = relationship("Resume", back_populates="applications")
    interviews      = relationship("Interview", back_populates="application", cascade="all, delete-orphan")


# ── Interview ────────────────────────────────────────────────
class Interview(Base):
    __tablename__ = "interviews"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id    = Column(UUID(as_uuid=True), ForeignKey("applications.id"), nullable=False)
    scheduled_at      = Column(DateTime, nullable=True)
    format            = Column(String(50), nullable=True)
    round             = Column(Integer, default=1)
    location_or_link  = Column(String(512), nullable=True)
    interviewer       = Column(String(255), nullable=True)
    outcome           = Column(String(50), nullable=True)
    prep_questions    = Column(Text, nullable=True)
    thank_you_sent    = Column(Boolean, default=False)
    thank_you_letter  = Column(Text, nullable=True)
    created_at        = Column(DateTime, server_default=func.now())

    application       = relationship("Application", back_populates="interviews")


# ── Job Alert ────────────────────────────────────────────────
class JobAlert(Base):
    __tablename__ = "job_alerts"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    keywords        = Column(String(255), nullable=False)
    location        = Column(String(255), nullable=True)
    email           = Column(String(255), nullable=False)
    is_active       = Column(Boolean, default=True)
    last_run_at     = Column(DateTime, nullable=True)
    frequency       = Column(String(20), default="daily")
    created_at      = Column(DateTime, server_default=func.now())

    user            = relationship("User", back_populates="job_alerts")
