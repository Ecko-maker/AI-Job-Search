# frontend/pages/resume_rewriter.py
# ─────────────────────────────────────────────────────────────
# Résumé rewriter page. Calls POST /resume/rewrite, shows original vs.
# checked rewrite side by side, and lists every line the checker
# blocked (unsupported skill, title, number or date) with the reason.
#
# Note: the backend only accepts raw résumé text — there is no
# PDF/DOCX extraction in this slice — so file upload here is
# limited to .txt, alongside pasting text directly.
# ─────────────────────────────────────────────────────────────

import requests
import streamlit as st

BACKEND_URL = "http://localhost:8001"

st.set_page_config(page_title="Résumé Rewriter", page_icon="📝", layout="wide")
st.title("📝 Résumé Rewriter")
st.write(
    "Paste your résumé and a target role (optionally a job description). Every rewritten line must "
    "trace back to a line of your original; lines that add skills, titles, numbers or dates you "
    "didn't write are blocked and shown below."
)


def rewrite_resume(resume_text: str, target_role: str, job_description: str) -> dict | None:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/resume/rewrite",
            json={"resume_text": resume_text, "target_role": target_role, "job_description": job_description},
            timeout=180,  # LLM rewrite of a full résumé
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
        st.error(f"Rewrite failed: {detail}")
        return None

    return resp.json()


uploaded = st.file_uploader("Upload a .txt résumé (optional)", type=["txt"])
default_text = ""
if uploaded is not None:
    try:
        default_text = uploaded.read().decode("utf-8", errors="ignore")
    except Exception:
        st.warning("Could not read the uploaded file as text.")

resume_text = st.text_area(
    "Or paste your résumé text",
    value=default_text,
    height=300,
    key="resume_rewriter_text",
)
target_role = st.text_input("Target role", placeholder="e.g. Senior Data Analyst")
job_description = st.text_area("Job description (optional)", height=150, key="resume_rewriter_jd")

if st.button("Rewrite Résumé", type="primary"):
    if not resume_text.strip():
        st.warning("Paste or upload a résumé first.")
    elif not target_role.strip():
        st.warning("Enter a target role.")
    else:
        with st.spinner("Rewriting your résumé..."):
            result = rewrite_resume(resume_text.strip(), target_role.strip(), job_description.strip())
        if result:
            st.session_state["rewritten_resume"] = result["rewritten_text"]
            st.session_state["rewrite_report"] = result
            st.session_state["original_resume"] = resume_text.strip()

if "rewritten_resume" in st.session_state:
    report = st.session_state.get("rewrite_report", {})
    st.divider()
    blocked = [line for line in report.get("lines", []) if line["status"] == "blocked"]
    if blocked:
        st.error(
            f"Blocked {len(blocked)} of {len(report['lines'])} rewritten lines for claims not in your "
            "original résumé. Your original wording is kept for those lines."
        )
        for line in blocked:
            with st.container(border=True):
                st.markdown(f"~~{line['text']}~~")
                for issue in line["issues"]:
                    st.markdown(f"- **{issue['kind']}** `{issue['value']}` — {issue['detail']}")
                if line["source_text"]:
                    st.caption("Kept instead: " + " / ".join(line["source_text"]))
    else:
        st.success(f"All {report.get('approved_count', 0)} rewritten lines trace back to your original résumé.")

    st.subheader("Original vs. Rewritten")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Original**")
        st.text_area(
            "Original résumé", value=st.session_state["original_resume"],
            height=400, disabled=True, label_visibility="collapsed",
        )
    with col2:
        st.markdown("**Rewritten**")
        st.text_area(
            "Rewritten résumé", value=st.session_state["rewritten_resume"],
            height=400, disabled=True, label_visibility="collapsed",
        )
    st.download_button(
        "Download rewritten résumé (.txt)",
        data=st.session_state["rewritten_resume"],
        file_name="rewritten_resume.txt",
        mime="text/plain",
    )
