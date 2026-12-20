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

    try:
        await init_db()
        logger.info("✅ Database ready")
    except Exception as e:
        # In production a missing database is fatal. Elsewhere, start anyway
        # so the DB-free features and /docs work; /health reports "degraded"
        # and DB-backed routes fail per request until the DB is reachable.
        if settings.is_production:
            raise
        logger.warning(f"⚠️  Database unavailable ({type(e).__name__}: {e}) — starting without it")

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
# Core routers always; experimental ones only with ENABLE_EXPERIMENTAL=true.
from features import include_routers
include_routers(app, settings.ENABLE_EXPERIMENTAL)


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
        "experimental": settings.ENABLE_EXPERIMENTAL,
    }


# ── Global error handler ──────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again."},
    )
