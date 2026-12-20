# backend/job_search.py
# ─────────────────────────────────────────────────────────────
# Job search (mock data) + the keyword BASELINE scorer.
# The served match score comes from backend/matching (embeddings +
# LLM rerank). keyword_baseline_score is kept as the comparison
# baseline for evals/ and is not shown to users.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

from backend.utils.text_cleaning import extract_keywords, normalize_text
from shared.constants import (
    DEFAULT_NUM_RESULTS,
    KEYWORD_OVERLAP_WEIGHT,
    SKILL_OVERLAP_WEIGHT,
    TITLE_RELEVANCE_WEIGHT,
)
from shared.types import JobSource

# "required_skills" is internal to this module for scoring — it is not part
# of schemas.JobListing and gets silently dropped when a job dict is turned
# into a JobListing response object.
_MOCK_JOBS: list[dict] = [
    {
        "id": "mock-1", "title": "Data Analyst", "company": "Northwind Analytics",
        "location": "Remote", "url": "https://example.com/jobs/mock-1",
        "source": JobSource.MOCK.value,
        "description": "Build dashboards and reports, analyze trends, and partner with "
                        "stakeholders to turn data into decisions.",
        "required_skills": ["SQL", "Python", "Tableau", "Excel", "Data Visualization"],
    },
    {
        "id": "mock-2", "title": "Backend Software Engineer", "company": "Fenwick Systems",
        "location": "Austin, TX", "url": "https://example.com/jobs/mock-2",
        "source": JobSource.MOCK.value,
        "description": "Design and build REST APIs and services powering our core platform, "
                        "with a focus on reliability and performance.",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "REST APIs"],
    },
    {
        "id": "mock-3", "title": "Frontend Developer", "company": "Lumen Studio",
        "location": "Remote", "url": "https://example.com/jobs/mock-3",
        "source": JobSource.MOCK.value,
        "description": "Build responsive, accessible web interfaces using modern JavaScript "
                        "frameworks in a fast-moving product team.",
        "required_skills": ["JavaScript", "React", "TypeScript", "CSS", "HTML"],
    },
    {
        "id": "mock-4", "title": "Product Manager", "company": "Skyline Labs",
        "location": "New York, NY", "url": "https://example.com/jobs/mock-4",
        "source": JobSource.MOCK.value,
        "description": "Own the roadmap for a core product area, working closely with "
                        "engineering, design, and data teams.",
        "required_skills": ["Product Strategy", "Roadmapping", "Agile", "SQL", "Stakeholder Management"],
    },
    {
        "id": "mock-5", "title": "Machine Learning Engineer", "company": "Vantage AI",
        "location": "Remote", "url": "https://example.com/jobs/mock-5",
        "source": JobSource.MOCK.value,
        "description": "Train and deploy ML models for production use cases, including "
                        "NLP pipelines running at scale on AWS.",
        "required_skills": ["Python", "PyTorch", "Machine Learning", "NLP", "AWS"],
    },
    {
        "id": "mock-6", "title": "Digital Marketing Specialist", "company": "Brightpath Media",
        "location": "Chicago, IL", "url": "https://example.com/jobs/mock-6",
        "source": JobSource.MOCK.value,
        "description": "Plan and run multi-channel campaigns, optimize for conversion, and "
                        "report on performance across SEO and paid channels.",
        "required_skills": ["SEO", "Google Analytics", "Content Strategy", "Email Marketing", "A/B Testing"],
    },
    {
        "id": "mock-7", "title": "DevOps Engineer", "company": "Cascade Cloud",
        "location": "Remote", "url": "https://example.com/jobs/mock-7",
        "source": JobSource.MOCK.value,
        "description": "Own CI/CD pipelines and cloud infrastructure, and help engineering "
                        "teams ship reliably to Kubernetes on AWS.",
        "required_skills": ["AWS", "Kubernetes", "Terraform", "CI/CD", "Docker"],
    },
    {
        "id": "mock-8", "title": "UX Designer", "company": "Formwork Design Co.",
        "location": "San Francisco, CA", "url": "https://example.com/jobs/mock-8",
        "source": JobSource.MOCK.value,
        "description": "Lead user research and craft wireframes and prototypes for a "
                        "growing consumer product.",
        "required_skills": ["Figma", "User Research", "Wireframing", "Prototyping", "UI Design"],
    },
]


def _skill_set(skills: list[str]) -> set[str]:
    return {s.strip().lower() for s in skills if isinstance(s, str) and s.strip()}


def matched_skills(job: dict, resume_profile: dict) -> list[str]:
    """Job's required skills that also appear in the résumé's skills."""
    job_skills = job.get("required_skills") or []
    resume_set = _skill_set(resume_profile.get("skills") or [])
    return [s for s in job_skills if s.strip().lower() in resume_set]


def missing_skills(job: dict, resume_profile: dict) -> list[str]:
    """Job's required skills that do NOT appear in the résumé's skills."""
    job_skills = job.get("required_skills") or []
    resume_set = _skill_set(resume_profile.get("skills") or [])
    return [s for s in job_skills if s.strip().lower() not in resume_set]


def _skill_overlap_score(job: dict, resume_profile: dict) -> float:
    job_skills = job.get("required_skills") or []
    if not job_skills:
        return 0.0
    hits = len(matched_skills(job, resume_profile))
    return 100 * hits / len(job_skills)


def _title_relevance_score(job: dict, resume_profile: dict) -> float:
    """Compare the job title against the résumé's target_role and most
    recent experience title, keeping the better of the two overlaps."""
    job_tokens = extract_keywords(job.get("title", ""))
    if not job_tokens:
        return 0.0

    candidates = []
    if resume_profile.get("target_role"):
        candidates.append(resume_profile["target_role"])
    experience = resume_profile.get("experience") or []
    if experience:
        candidates.append(experience[0].get("title", ""))

    best = 0.0
    for title in candidates:
        title_tokens = extract_keywords(title)
        if not title_tokens:
            continue
        overlap = job_tokens & title_tokens
        best = max(best, 100 * len(overlap) / len(job_tokens))
    return best


def keyword_overlap(job: dict, resume_profile: dict) -> float:
    """Broad keyword overlap between the job's title+description and the
    full résumé text (0-100)."""
    job_text = f"{job.get('title', '')} {job.get('description', '')}"
    job_keywords = extract_keywords(job_text)
    if not job_keywords:
        return 0.0
    resume_keywords = extract_keywords(resume_profile.get("raw_text", ""))
    overlap = job_keywords & resume_keywords
    return round(100 * len(overlap) / len(job_keywords), 2)


def keyword_baseline_score(job: dict, resume_profile: dict) -> int:
    """
    Keyword BASELINE (evals only, not served). Weighted 0-100 combining:
      - skill overlap (required skills present in résumé)      — 50%
      - title relevance (job title vs target role/recent title) — 25%
      - keyword overlap (broad JD-vs-résumé text overlap)       — 25%
    Weights come from shared.constants and sum to 100.
    """
    skill_score = _skill_overlap_score(job, resume_profile)
    title_score = _title_relevance_score(job, resume_profile)
    kw_score = keyword_overlap(job, resume_profile)

    weighted = (
        skill_score * SKILL_OVERLAP_WEIGHT
        + title_score * TITLE_RELEVANCE_WEIGHT
        + kw_score * KEYWORD_OVERLAP_WEIGHT
    ) / 100
    return round(max(0.0, min(100.0, weighted)))


def search_jobs(
    query: str,
    location: str = "",
    num_results: int = DEFAULT_NUM_RESULTS,
) -> list[dict]:
    """
    Filter the mock job list by query/location. Returns copies of the job
    dicts in list order, capped to num_results. Scoring happens in
    backend/matching (see spec_main.jobs_search), not here.
    """
    query_terms = normalize_text(query).split()
    location_norm = normalize_text(location)

    results: list[dict] = []
    for job in _MOCK_JOBS:
        haystack = normalize_text(f"{job['title']} {job['company']} {job['description']}")
        if query_terms and not any(term in haystack for term in query_terms):
            continue

        job_location_norm = normalize_text(job.get("location", ""))
        if location_norm and job_location_norm != "remote" and location_norm not in job_location_norm:
            continue

        results.append(dict(job))  # copy — never mutate _MOCK_JOBS

    return results[:num_results]
