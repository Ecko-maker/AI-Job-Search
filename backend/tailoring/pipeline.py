# backend/tailoring/pipeline.py
# ─────────────────────────────────────────────────────────────
# Tailor a résumé with an LLM, then run every output line through
# the checker. The LLM only proposes; checker.py decides what ships.
#
#   tailor_resume(...)        sync  (spec_main, evals)
#   tailor_resume_async(...)  async (main app)
#
# llm_call(prompt, system) returns parsed JSON (dict/list) or raw text.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import re
from typing import Awaitable, Callable

from .checker import CheckReport, check_tailored, split_source_lines

LLMCall = Callable[[str, str], object]
AsyncLLMCall = Callable[[str, str], Awaitable[object]]

MAX_RESUME_LINES = 200
MAX_JOB_CHARS = 5000

TAILOR_SYSTEM = (
    "You tailor résumés without inventing anything. You may reword, reorder, merge or drop lines, "
    "but every fact you write must come from the résumé lines you cite. Return ONLY valid JSON."
)


class TailoringError(RuntimeError):
    """The LLM output couldn't be turned into tailored lines."""


def build_tailor_prompt(resume_text: str, target_role: str = "", job_text: str = "") -> str:
    lines = split_source_lines(resume_text)[:MAX_RESUME_LINES]
    numbered = "\n".join(f"[L{s.id}] {s.text}" for s in lines)
    target = []
    if target_role:
        target.append(f"Target role: {target_role}")
    if job_text:
        target.append(f"<job_description>\n{job_text[:MAX_JOB_CHARS]}\n</job_description>")
    target_block = "\n\n".join(target) or "Target: make the résumé clearer and more impactful for its current direction."

    return f"""Tailor this résumé for the target below.

{target_block}

The résumé, one line per [L#] id:
<resume>
{numbered}
</resume>

Rules — a separate checker enforces them and blocks any line that breaks one:
1. Output the full tailored résumé as a list of lines (headings, role lines and bullets alike).
2. Every line cites the [L#] ids it is based on in "source_lines". Copy headings, contact and
   role/date lines verbatim and cite their own id.
3. Use only facts in the cited lines. Do NOT add numbers, percentages, dates, tools, skills,
   employers or job titles that are not in those lines — even if the job asks for them.
   If a number or date belongs to a bullet, cite the line it appears in.
4. You may reword for clarity, put the most relevant experience first, use the job's
   vocabulary for things the résumé already shows, and drop irrelevant lines.

Return JSON exactly in this shape, nothing else:
{{"lines": [{{"text": "...", "source_lines": [1]}}]}}"""


def _parse_ids(value) -> list[int]:
    if isinstance(value, (int, str)):
        value = [value]
    ids = []
    for v in value or []:
        m = re.fullmatch(r"\s*L?(\d+)\s*", str(v), flags=re.IGNORECASE)
        if m:
            ids.append(int(m.group(1)))
    return ids


def parse_tailor_response(raw) -> list[dict]:
    """→ [{"text", "source_lines": [int]}]. Raises TailoringError if unusable."""
    if isinstance(raw, dict) and "raw_text" in raw and "lines" not in raw:
        raw = raw["raw_text"]
    if isinstance(raw, str):
        text = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", text, re.DOTALL)
            if not m:
                raise TailoringError("LLM did not return JSON.")
            try:
                raw = json.loads(m.group(0))
            except json.JSONDecodeError as e:
                raise TailoringError("LLM returned malformed JSON.") from e

    items = raw.get("lines", raw.get("bullets")) if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        raise TailoringError("LLM response has no 'lines' list.")

    out = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"].strip():
            out.append({"text": item["text"].strip(), "source_lines": _parse_ids(item.get("source_lines"))})
    if not out:
        raise TailoringError("LLM returned no tailored lines.")
    return out


def tailor_resume(resume_text: str, llm_call: LLMCall, target_role: str = "", job_text: str = "") -> CheckReport:
    if not split_source_lines(resume_text):
        raise ValueError("Résumé text is empty.")
    raw = llm_call(build_tailor_prompt(resume_text, target_role, job_text), TAILOR_SYSTEM)
    return check_tailored(resume_text, parse_tailor_response(raw), job_text)


async def tailor_resume_async(resume_text: str, llm_call: AsyncLLMCall, target_role: str = "", job_text: str = "") -> CheckReport:
    if not split_source_lines(resume_text):
        raise ValueError("Résumé text is empty.")
    raw = await llm_call(build_tailor_prompt(resume_text, target_role, job_text), TAILOR_SYSTEM)
    return check_tailored(resume_text, parse_tailor_response(raw), job_text)
