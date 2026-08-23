# backend/main.py
# ─────────────────────────────────────────────────────────────
# FastAPI application entry point.
# Run with: uvicorn main:app --reload --port 8000
# ─────────────────────────────────────────────────────────────

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database import init_db

logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"   Environment: {settings.APP_ENV}")
    logger.info(f"   Gemini configured: {bool(settings.GEMINI_API_KEY)}")
    logger.info(f"   Claude configured: {bool(settings.ANTHROPIC_API_KEY)}")

    if settings.is_using_default_secret_key:
        if settings.is_production:
            raise RuntimeError(
                "SECRET_KEY is still the default dev value. Refusing to start in "
                "production — set a real SECRET_KEY (32+ random characters) in "
                "your environment before deploying."
            )
        logger.warning(
            "⚠️  SECRET_KEY is the default dev value — every JWT this app issues "
            "can be forged. Fine for local development, but set a real SECRET_KEY "
            "before deploying to production."
        )

    await init_db()
    logger.info("✅ Database ready")

    yield

    # Shutdown
    logger.info("🛑 Shutting down")


# ── App ───────────────────────────────────────────────────────
app = FastAPI(
    title       = settings.APP_NAME,
    version     = settings.APP_VERSION,
    description = "AI-powered job search assistant API",
    docs_url    = "/docs" if settings.DEBUG else None,
    redoc_url   = "/redoc" if settings.DEBUG else None,
    lifespan    = lifespan,
)


# ── Middleware ────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = settings.cors_origins_list,
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ── Routers ───────────────────────────────────────────────────
from routers.auth import router as auth_router
app.include_router(auth_router, prefix=f"{settings.API_PREFIX}/auth", tags=["Auth"])

from routers.resume import router as resume_router
app.include_router(resume_router, prefix=f"{settings.API_PREFIX}/resume", tags=["Resume"])

from routers.jobs import router as jobs_router
app.include_router(jobs_router, prefix=f"{settings.API_PREFIX}/jobs", tags=["Jobs"])

from routers.interview import router as interview_router
app.include_router(interview_router, prefix=f"{settings.API_PREFIX}/interview", tags=["Interview"])

from routers.research import router as research_router
app.include_router(research_router, prefix=f"{settings.API_PREFIX}/research", tags=["Research"])

from routers.tracker import router as tracker_router
app.include_router(tracker_router, prefix=f"{settings.API_PREFIX}/tracker", tags=["Tracker"])

from routers.analytics import router as analytics_router
app.include_router(analytics_router, prefix=f"{settings.API_PREFIX}/analytics", tags=["Analytics"])

from routers.linkedin import router as linkedin_router
app.include_router(linkedin_router, prefix=f"{settings.API_PREFIX}/linkedin", tags=["LinkedIn"])

from routers.salary import router as salary_router
app.include_router(salary_router, prefix=f"{settings.API_PREFIX}/salary", tags=["Salary"])

from routers.cold_email import router as cold_email_router
app.include_router(cold_email_router, prefix=f"{settings.API_PREFIX}/cold-email", tags=["Cold Email"])

from routers.alerts import router as alerts_router
app.include_router(alerts_router, prefix=f"{settings.API_PREFIX}/alerts", tags=["Alerts"])

from routers.referrals import router as referrals_router
app.include_router(referrals_router, prefix=f"{settings.API_PREFIX}/referrals", tags=["Referrals"])


# ── Health endpoints ──────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "app":     settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status":  "running",
        "docs":    "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    from sqlalchemy import text
    from database import engine
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"

    return {
        "status":  "ok" if db_status == "ok" else "degraded",
        "version": settings.APP_VERSION,
        "env":     settings.APP_ENV,
        "database": db_status,
        "ai": {
            "gemini_configured":  bool(settings.GEMINI_API_KEY),
            "claude_configured":  bool(settings.ANTHROPIC_API_KEY),
        },
    }


@app.get(f"{settings.API_PREFIX}/config/status", tags=["Health"])
async def config_status():
    return {
        "gemini":  bool(settings.GEMINI_API_KEY),
        "claude":  bool(settings.ANTHROPIC_API_KEY),
        "google_oauth": bool(settings.GOOGLE_CLIENT_ID),
        "github_oauth": bool(settings.GITHUB_CLIENT_ID),
        "email":   bool(settings.RESEND_API_KEY),
        "adzuna":  bool(settings.ADZUNA_APP_ID),
    }


# ── Global error handler ──────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again."},
    )
