# backend/features.py
# ─────────────────────────────────────────────────────────────
# Core vs. experimental features.
#
# The portfolio core is job matching (embeddings + LLM rerank) and
# checked résumé tailoring. Everything else is EXPERIMENTAL: not
# evaluated, not covered by the tailoring checker, some of it known
# broken. It is off unless ENABLE_EXPERIMENTAL=true:
#   - experimental routers are not registered at all (404, absent from /docs)
#   - experimental endpoints inside core routers depend on require_experimental
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import importlib

from fastapi import FastAPI, HTTPException

from config import settings

# (module, url prefix, OpenAPI tag)
CORE_ROUTERS = [
    ("routers.auth", "/auth", "Auth"),
    ("routers.resume", "/resume", "Resume"),
    ("routers.jobs", "/jobs", "Jobs"),
    ("routers.interview", "/interview", "Interview"),
    ("routers.research", "/research", "Research"),
    ("routers.tracker", "/tracker", "Tracker"),
    ("routers.analytics", "/analytics", "Analytics"),
]

EXPERIMENTAL_ROUTERS = [
    ("routers.linkedin", "/linkedin", "LinkedIn"),
    ("routers.salary", "/salary", "Salary"),
    ("routers.cold_email", "/cold-email", "Cold Email"),
    ("routers.alerts", "/alerts", "Alerts"),
    ("routers.referrals", "/referrals", "Referrals"),
]


def include_routers(app: FastAPI, experimental: bool) -> None:
    for module, prefix, tag in CORE_ROUTERS:
        app.include_router(importlib.import_module(module).router, prefix=f"{settings.API_PREFIX}{prefix}", tags=[tag])
    if experimental:
        for module, prefix, tag in EXPERIMENTAL_ROUTERS:
            app.include_router(importlib.import_module(module).router, prefix=f"{settings.API_PREFIX}{prefix}",
                               tags=[f"{tag} (experimental)"])


def require_experimental() -> None:
    """FastAPI dependency for experimental endpoints inside core routers."""
    if not settings.ENABLE_EXPERIMENTAL:
        raise HTTPException(status_code=404, detail="This feature is experimental and disabled. Set ENABLE_EXPERIMENTAL=true to use it.")
