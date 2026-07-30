# backend/services/job_fetcher.py
# ─────────────────────────────────────────────────────────────
# Fetches jobs from free public APIs concurrently.
# Sources: RemoteOK, We Work Remotely, Adzuna, The Muse
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import asyncio
import re
from dataclasses import dataclass, field
from typing import Any

import feedparser
import httpx

from config import settings


@dataclass
class JobListing:
    source:          str
    external_id:     str
    title:           str
    company:         str
    location:        str
    is_remote:       bool
    job_type:        str
    description:     str
    apply_url:       str
    posted_at:       str = ""
    salary_min:      int | None = None
    salary_max:      int | None = None
    salary_currency: str = "USD"
    tags:            list[str] = field(default_factory=list)
    ats_score:       float | None = None
    ats_breakdown:   dict | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text or "").strip()


def _safe_date(value: Any) -> str:
    if not value: return ""
    try:
        from dateutil import parser as dp
        return dp.parse(str(value)).strftime("%Y-%m-%d")
    except Exception:
        return str(value)[:10]


# ── RemoteOK ──────────────────────────────────────────────────
async def fetch_remoteok(keywords: str) -> list[JobListing]:
    kw = keywords.lower().split()
    async with httpx.AsyncClient(timeout=15) as c:
        try:
            r    = await c.get("https://remoteok.com/api", headers={"User-Agent": "JobSearchAssistant/1.0"})
            data = r.json()
        except Exception:
            return []
    jobs = []
    for job in data:
        if not isinstance(job, dict) or "id" not in job: continue
        title = job.get("position", "")
        desc  = _strip_html(job.get("description", ""))
        text  = (title + " " + desc + " " + " ".join(job.get("tags", []))).lower()
        if kw and not any(k in text for k in kw): continue
        jobs.append(JobListing(
            source="remoteok", external_id=str(job.get("id", "")),
            title=title, company=job.get("company", ""),
            location="Remote", is_remote=True, job_type="full-time",
            description=desc[:3000], apply_url=job.get("url", ""),
            posted_at=_safe_date(job.get("date")),
            salary_min=int(job["salary_min"]) if job.get("salary_min") else None,
            salary_max=int(job["salary_max"]) if job.get("salary_max") else None,
            tags=job.get("tags", []),
        ))
    return jobs


# ── We Work Remotely ──────────────────────────────────────────
async def fetch_wwr(keywords: str) -> list[JobListing]:
    loop = asyncio.get_running_loop()
    feed = await loop.run_in_executor(
        None, feedparser.parse, "https://weworkremotely.com/remote-jobs.rss"
    )
    kw   = keywords.lower().split()
    jobs = []
    for entry in feed.entries:
        title   = entry.get("title", "")
        summary = _strip_html(entry.get("summary", ""))
        text    = (title + " " + summary).lower()
        if kw and not any(k in text for k in kw): continue
        parts   = title.split(":", 1)
        company = parts[0].strip() if len(parts) > 1 else ""
        j_title = parts[1].strip() if len(parts) > 1 else title
        jobs.append(JobListing(
            source="weworkremotely", external_id=entry.get("id", entry.get("link", "")),
            title=j_title, company=company,
            location="Remote", is_remote=True, job_type="full-time",
            description=summary[:3000], apply_url=entry.get("link", ""),
            posted_at=_safe_date(entry.get("published")),
            tags=[t.get("term", "") for t in entry.get("tags", [])],
        ))
    return jobs


# ── Adzuna ────────────────────────────────────────────────────
async def fetch_adzuna(keywords: str, location: str = "") -> list[JobListing]:
    if not settings.ADZUNA_APP_ID or not settings.ADZUNA_APP_KEY:
        return []
    params = {
        "app_id":  settings.ADZUNA_APP_ID,
        "app_key": settings.ADZUNA_APP_KEY,
        "results_per_page": 50,
        "what":    keywords,
        "content-type": "application/json",
    }
    if location: params["where"] = location
    async with httpx.AsyncClient(timeout=15) as c:
        try:
            r    = await c.get("https://api.adzuna.com/v1/api/jobs/us/search/1", params=params)
            data = r.json()
        except Exception:
            return []
    jobs = []
    for job in data.get("results", []):
        jobs.append(JobListing(
            source="adzuna", external_id=str(job.get("id", "")),
            title=job.get("title", ""),
            company=job.get("company", {}).get("display_name", ""),
            location=job.get("location", {}).get("display_name", ""),
            is_remote="remote" in (job.get("title","") + job.get("description","")).lower(),
            job_type=job.get("contract_type", "full-time"),
            description=_strip_html(job.get("description", ""))[:3000],
            apply_url=job.get("redirect_url", ""),
            posted_at=_safe_date(job.get("created")),
            salary_min=int(job["salary_min"]) if job.get("salary_min") else None,
            salary_max=int(job["salary_max"]) if job.get("salary_max") else None,
        ))
    return jobs


# ── The Muse ──────────────────────────────────────────────────
async def fetch_the_muse(keywords: str, location: str = "") -> list[JobListing]:
    params: dict = {"page": 1, "descending": "true"}
    if settings.THE_MUSE_API_KEY: params["api_key"] = settings.THE_MUSE_API_KEY
    if keywords:  params["name"]     = keywords
    if location:  params["location"] = location
    async with httpx.AsyncClient(timeout=15) as c:
        try:
            r    = await c.get("https://www.themuse.com/api/public/jobs", params=params)
            data = r.json()
        except Exception:
            return []
    jobs = []
    for job in data.get("results", []):
        locs = [l.get("name", "") for l in job.get("locations", [])]
        desc = " ".join(_strip_html(c.get("body", "")) for c in job.get("contents", []))
        jobs.append(JobListing(
            source="themuse", external_id=str(job.get("id", "")),
            title=job.get("name", ""), company=job.get("company", {}).get("name", ""),
            location=", ".join(locs),
            is_remote=any("remote" in l.lower() for l in locs),
            job_type="full-time", description=desc[:3000],
            apply_url=job.get("refs", {}).get("landing_page", ""),
            posted_at=_safe_date(job.get("publication_date")),
            tags=[c.get("name", "") for c in job.get("categories", [])],
        ))
    return jobs


# ── ORCHESTRATOR ──────────────────────────────────────────────
async def fetch_all_jobs(keywords: str, location: str = "") -> list[JobListing]:
    results = await asyncio.gather(
        fetch_remoteok(keywords),
        fetch_wwr(keywords),
        fetch_adzuna(keywords, location),
        fetch_the_muse(keywords, location),
        return_exceptions=True,
    )
    all_jobs: list[JobListing] = []
    seen:     set[str]         = set()
    for r in results:
        if not isinstance(r, list): continue
        for job in r:
            if job.apply_url and job.apply_url not in seen:
                seen.add(job.apply_url)
                all_jobs.append(job)
    return all_jobs
