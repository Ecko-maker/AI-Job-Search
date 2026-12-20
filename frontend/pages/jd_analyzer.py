# frontend/pages/jd_analyzer.py
# ─────────────────────────────────────────────────────────────
# Job description analyzer page. Calls POST /jd/analyze and
# displays extracted title, seniority, skills, requirements,
# and a plain-language summary.
# ─────────────────────────────────────────────────────────────

import requests
import streamlit as st

BACKEND_URL = "http://localhost:8001"

st.set_page_config(page_title="JD Analyzer", page_icon="📋", layout="wide")
st.title("📋 Job Description Analyzer")
st.write("Paste a job description to extract its title, seniority, required skills, and requirements.")


def analyze_jd(jd_text: str) -> dict | None:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/jd/analyze",
            json={"jd_text": jd_text},
            timeout=30,
        )
    except requests.exceptions.ConnectionError:
        st.error(f"Could not reach the backend at {BACKEND_URL}. Is it running?")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")
        return None

    if resp.status_code != 200:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        st.error(f"Analysis failed: {detail}")
        return None

    return resp.json()


jd_text = st.text_area(
    "Paste the job description",
    height=300,
    key="jd_analyzer_text",
    placeholder="Paste the full job posting text here...",
)

if st.button("Analyze Job Description", type="primary"):
    if not jd_text.strip():
        st.warning("Paste a job description first.")
    else:
        with st.spinner("Analyzing job description..."):
            result = analyze_jd(jd_text.strip())
        if result:
            st.session_state["jd_analysis"] = result

result = st.session_state.get("jd_analysis")

if result:
    st.divider()

    header = result.get("title") or "Untitled role"
    seniority = (result.get("seniority") or "unknown").replace("_", " ").title()
    st.subheader(header)
    st.caption(f"Seniority: {seniority}")

    if result.get("summary"):
        st.markdown(f"**Summary:** {result['summary']}")

    skills = result.get("skills") or []
    if skills:
        st.markdown("**Skills**")
        st.markdown(" ".join(f"`{skill}`" for skill in skills))
    else:
        st.caption("No skills extracted.")

    requirements = result.get("requirements") or []
    if requirements:
        st.markdown("**Requirements**")
        for req in requirements:
            st.markdown(f"- {req}")
    else:
        st.caption("No specific requirements extracted.")
else:
    st.info("Paste a job description above and click **Analyze Job Description** to get started.")
