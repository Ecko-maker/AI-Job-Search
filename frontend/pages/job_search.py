# frontend/pages/job_search.py
# ─────────────────────────────────────────────────────────────
# Job search + match score dashboard.
# Calls the standalone spec backend at BACKEND_URL:
#   POST /resume/parse  (optional, to build a ResumeProfile)
#   POST /jobs/search
#   POST /jobs/match
# ─────────────────────────────────────────────────────────────

import requests
import streamlit as st

BACKEND_URL = "http://localhost:8001"

st.set_page_config(page_title="Job Search", page_icon="🔎", layout="wide")
st.title("🔎 Job Search & Match Scores")


# ── API helpers ──────────────────────────────────────────────

def parse_resume(resume_text: str) -> dict | None:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/resume/parse",
            json={"resume_text": resume_text},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Could not parse résumé: {e}")
        return None


def search_jobs(query: str, location: str, num_results: int, resume_profile: dict | None) -> dict | None:
    payload: dict = {"query": query, "location": location, "num_results": num_results}
    if resume_profile:
        payload["resume_profile"] = resume_profile
    try:
        resp = requests.post(f"{BACKEND_URL}/jobs/search", json=payload, timeout=120)  # embed + LLM rerank
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running?")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Job search failed: {e}")
        return None


def match_job(resume_profile: dict, job: dict) -> dict | None:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/jobs/match",
            json={"resume_profile": resume_profile, "job": job},
            timeout=120,  # embed + LLM rerank
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Match check failed: {e}")
        return None


# ── Optional résumé input for match scoring ──────────────────

with st.expander("Add your résumé for match scoring (optional)"):
    resume_text = st.text_area(
        "Paste résumé text",
        height=200,
        key="job_search_resume_text",
        placeholder="Paste your résumé here to enable match scores and missing-skills insights...",
    )
    st.caption("Leave blank to search without match scoring.")


# ── Search filters ────────────────────────────────────────────

with st.form("job_search_form"):
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        query = st.text_input("Job title / keywords", placeholder="e.g. Data Analyst")
    with col2:
        location = st.text_input("Location", placeholder="e.g. Remote")
    with col3:
        num_results = st.number_input("Results", min_value=1, max_value=50, value=10, step=1)
    submitted = st.form_submit_button("Search Jobs")

if submitted:
    if not query.strip():
        st.warning("Enter a job title or keyword to search.")
    else:
        resume_profile = None
        if resume_text.strip():
            with st.spinner("Parsing résumé..."):
                resume_profile = parse_resume(resume_text)
        with st.spinner("Searching jobs..."):
            result = search_jobs(query.strip(), location.strip(), int(num_results), resume_profile)
        if result:
            st.session_state["job_search_results"] = result
            st.session_state["job_search_resume_profile"] = resume_profile


# ── Results ───────────────────────────────────────────────────

result = st.session_state.get("job_search_results")

if not result:
    st.info("Enter a query above and click **Search Jobs** to get started.")
else:
    jobs = result.get("jobs", [])
    st.subheader(f'Results for "{result.get("query", "")}" ({result.get("total_results", len(jobs))} found)')

    if not jobs:
        st.info("No jobs found. Try a different query or location.")

    resume_profile = st.session_state.get("job_search_resume_profile")

    for job in jobs:
        job_id = job.get("id", job.get("title", "unknown"))
        score = job.get("match_score")
        header = f"{job.get('title', 'Untitled')} — {job.get('company', 'Unknown company')}"
        if score is not None:
            header += f"  ·  Match: {score}/100"

        with st.expander(header):
            st.write(f"**Location:** {job.get('location') or 'N/A'}")
            st.write(f"**Source:** {job.get('source') or 'N/A'}")
            if job.get("url"):
                st.markdown(f"[View posting]({job['url']})")
            if job.get("description"):
                st.write(job["description"][:1000])

            required = job.get("required_skills") or []
            if required:
                st.markdown("**Required skills:** " + " ".join(f"`{s}`" for s in required))

            if score is not None:
                st.progress(min(max(score, 0), 100) / 100)
            if job.get("match_reason"):
                st.markdown(f"**Why this score:** {job['match_reason']}")
                if job.get("embedding_similarity") is not None:
                    st.caption(f"{job.get('match_method', '')} · embedding similarity {job['embedding_similarity']:.2f}")

            matched = job.get("matched_skills") or []
            missing = job.get("missing_skills") or []
            if matched:
                st.markdown("**✅ Matched skills:** " + ", ".join(matched))
            if missing:
                st.markdown("**⚠️ Missing skills:** " + ", ".join(missing))

            if not resume_profile:
                st.caption("Add a résumé above to enable match scoring and detailed explanations.")
            else:
                if st.button("Re-score this job", key=f"match_btn_{job_id}"):
                    with st.spinner("Analyzing match..."):
                        match_result = match_job(resume_profile, job)
                    if match_result:
                        st.session_state[f"match_result_{job_id}"] = match_result

                match_result = st.session_state.get(f"match_result_{job_id}")
                if match_result:
                    st.markdown("---")
                    score_txt = match_result.get("match_score")
                    st.markdown(f"**Match Score:** {score_txt if score_txt is not None else 'not scored'}/100")
                    st.markdown(f"**Why:** {match_result.get('reason', '')}")
                    st.caption(
                        f"{match_result.get('method', '')} · {match_result.get('embedder', '')} · "
                        f"embedding similarity {match_result.get('embedding_similarity', 0):.2f}"
                    )
                    if match_result.get("matched_skills"):
                        st.markdown("**Matched:** " + ", ".join(match_result["matched_skills"]))
                    if match_result.get("missing_skills"):
                        st.markdown("**Missing:** " + ", ".join(match_result["missing_skills"]))
