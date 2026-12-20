"""Experimental features are off unless ENABLE_EXPERIMENTAL is set: backend/features.py."""

import sys
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

# The main app imports its modules as top-level (`config`, `routers.*`), like uvicorn run from backend/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import features  # noqa: E402

EXPERIMENTAL_PREFIXES = ["/salary", "/linkedin", "/cold-email", "/referrals", "/alerts"]


def paths(experimental: bool) -> set[str]:
    app = FastAPI()
    features.include_routers(app, experimental)
    return {r.path for r in app.routes}


@pytest.mark.parametrize("prefix", EXPERIMENTAL_PREFIXES)
def test_experimental_routers_absent_by_default(prefix):
    api = features.settings.API_PREFIX
    assert not any(p.startswith(api + prefix) for p in paths(False))
    assert any(p.startswith(api + prefix) for p in paths(True))


def test_core_routers_always_present():
    api = features.settings.API_PREFIX
    for experimental in (False, True):
        got = paths(experimental)
        for core in ("/resume/tailor", "/resume/rewrite", "/jobs/search"):
            assert api + core in got


def test_flag_defaults_off():
    assert features.settings.model_fields["ENABLE_EXPERIMENTAL"].default is False


@pytest.mark.parametrize("enabled, status", [(False, 404), (True, 200)])
def test_require_experimental_guards_endpoints(monkeypatch, enabled, status):
    monkeypatch.setattr(features.settings, "ENABLE_EXPERIMENTAL", enabled)
    app = FastAPI()

    @app.get("/x", dependencies=[Depends(features.require_experimental)])
    def x():
        return {"ok": True}

    res = TestClient(app).get("/x")
    assert res.status_code == status
    if not enabled:
        assert "ENABLE_EXPERIMENTAL" in res.json()["detail"]


def test_cover_letter_and_gap_analysis_are_guarded():
    import routers.resume as resume

    guarded = {r.path for r in resume.router.routes
               if any(d.call is features.require_experimental for d in r.dependant.dependencies)}
    assert guarded == {"/cover-letter", "/gap-analysis"}
