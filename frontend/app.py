# frontend/app.py
# ─────────────────────────────────────────────────────────────
# Streamlit entry point. Pages under frontend/pages/ are picked
# up automatically by Streamlit's multipage navigation.
# Run with: streamlit run frontend/app.py
# ─────────────────────────────────────────────────────────────

import requests
import streamlit as st

BACKEND_URL = "http://localhost:8001"

st.set_page_config(page_title="AI Job Search Assistant", page_icon="🧭", layout="wide")

st.title("🧭 AI Job Search Assistant")
st.write(
    "Parse and rewrite your résumé, analyze job descriptions, and search jobs "
    "with AI-powered match scoring — all in one place."
)


def check_backend() -> bool:
    try:
        resp = requests.get(f"{BACKEND_URL}/health", timeout=3)
        return resp.status_code == 200
    except requests.exceptions.RequestException:
        return False


with st.sidebar:
    st.subheader("Backend status")
    if check_backend():
        st.success(f"Connected to {BACKEND_URL}")
    else:
        st.error(f"Cannot reach backend at {BACKEND_URL}")
        st.caption("Start it with:")
        st.code("uvicorn backend.spec_main:app --reload --port 8001", language="bash")

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("📝 Résumé Rewriter")
    st.write("Rewrite your résumé for a role; any line that adds a claim you didn't make is blocked.")
    st.page_link("pages/resume_rewriter.py", label="Open Résumé Rewriter", icon="📝")

with col2:
    st.subheader("📋 JD Analyzer")
    st.write("Paste a job description and extract skills, requirements, and seniority.")
    st.page_link("pages/jd_analyzer.py", label="Open JD Analyzer", icon="📋")

with col3:
    st.subheader("🔎 Job Search")
    st.write("Search jobs and see match scores, matched skills, and missing skills.")
    st.page_link("pages/job_search.py", label="Open Job Search", icon="🔎")
