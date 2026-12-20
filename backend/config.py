# backend/config.py
# ─────────────────────────────────────────────────────────────
# Central configuration — all settings loaded from environment.
# Never hardcode secrets here.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Resolve relative to this file so both entry points (backend/main.py
        # run from backend/, backend/spec_main.py run from the repo root)
        # read the same backend/.env.
        env_file=str(Path(__file__).resolve().parent / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ───────────────────────────────────────────────────
    APP_NAME:        str  = "Job Search Assistant API"
    APP_VERSION:     str  = "1.0.0"
    APP_ENV:         str  = "development"   # development | staging | production
    DEBUG:           bool = True
    API_PREFIX:      str  = "/api/v1"

    # Experimental features (salary, LinkedIn, cold email, referrals, alerts,
    # cover letter, gap analysis): not evaluated or checked. Off by default.
    ENABLE_EXPERIMENTAL: bool = False

    # ── Security ──────────────────────────────────────────────
    # NOTE: this default is for local dev only. It signs every JWT this
    # app issues — anyone who knows it can forge tokens for any user.
    # Startup refuses to run in production without a real SECRET_KEY
    # (see is_using_default_secret_key / main.py's lifespan check).
    SECRET_KEY:      str  = "change-this-secret-key-in-production-min-32-chars"
    JWT_ALGORITHM:   str  = "HS256"
    JWT_EXPIRE_MINS: int  = 60 * 24 * 7    # 7 days

    # ── CORS ──────────────────────────────────────────────────
    # Comma-separated list of allowed origins
    CORS_ORIGINS:    str  = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    # ── Database (Supabase PostgreSQL) ────────────────────────
    DATABASE_URL:    str  = ""     # postgresql://user:pass@host:5432/db
    SUPABASE_URL:    str  = ""
    SUPABASE_KEY:    str  = ""     # anon/public key
    SUPABASE_SERVICE_KEY: str = "" # service role key (server-side only)

    # ── Redis (Upstash) ───────────────────────────────────────
    REDIS_URL:       str  = "redis://localhost:6379"

    # ── AI model names ────────────────────────────────────────
    # The ONLY place model names live. Override via GEMINI_MODEL /
    # CLAUDE_MODEL env vars; nothing else in the codebase may hard-code one.

    # ── AI — Free Tier (Gemini) ───────────────────────────────
    GEMINI_API_KEY:  str  = ""
    GEMINI_MODEL:    str  = "gemini-3.5-flash-lite"   # stable; most generous free-tier quota

    # ── AI — Premium Tier (Claude — YOUR key) ─────────────────
    # This is YOUR Anthropic key for Mode 2 (premium users)
    ANTHROPIC_API_KEY:  str = ""
    CLAUDE_MODEL:       str = "claude-opus-5-5"
    CLAUDE_MAX_TOKENS:  int = 16000   # thinking tokens count toward this on current models

    # ── Match scoring (embeddings + LLM rerank) ───────────────
    # Embeddings use the server's Gemini key for every tier (Anthropic has no
    # embeddings endpoint). Without GEMINI_API_KEY the matcher falls back to
    # local TF-IDF and labels results "lexical-tfidf".
    EMBEDDING_MODEL:     str = "gemini-embedding-001"
    MATCH_RERANK_TOP_K:  int = 10    # jobs per search sent to the LLM for score + reason

    # ── Daily limits for Mode 2 (premium on your key) ─────────
    PREMIUM_DAILY_RESUME_OPS:  int = 10
    PREMIUM_DAILY_JOB_SCORING: int = 20
    PREMIUM_DAILY_INTERVIEW:   int = 5
    PREMIUM_DAILY_RESEARCH:    int = 5
    PREMIUM_DAILY_OTHER:       int = 10

    # ── OAuth ─────────────────────────────────────────────────
    GOOGLE_CLIENT_ID:     str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GITHUB_CLIENT_ID:     str = ""
    GITHUB_CLIENT_SECRET: str = ""

    # ── Email (Resend) ────────────────────────────────────────
    RESEND_API_KEY:   str = ""
    EMAIL_FROM:       str = "noreply@jobsearchassistant.app"
    EMAIL_FROM_NAME:  str = "Job Search Assistant"

    # ── File Storage (Supabase Storage / S3) ──────────────────
    STORAGE_BUCKET:   str = "resumes"
    MAX_FILE_SIZE_MB: int = 10

    # ── Job Board APIs (optional — improves results) ──────────
    ADZUNA_APP_ID:    str = ""
    ADZUNA_APP_KEY:   str = ""
    THE_MUSE_API_KEY: str = ""

    # ── Frontend ──────────────────────────────────────────────
    FRONTEND_URL:     str = "http://localhost:3000"

    # ── Monitoring ────────────────────────────────────────────
    SENTRY_DSN:       str = ""

    # ── Computed properties ───────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    @property
    def is_using_default_secret_key(self) -> bool:
        return self.SECRET_KEY == Settings.model_fields["SECRET_KEY"].default


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ── Singleton ─────────────────────────────────────────────────
settings = get_settings()
