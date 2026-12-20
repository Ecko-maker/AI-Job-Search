# evals/run_fabrication.py
# ─────────────────────────────────────────────────────────────
# Fabrication eval: does any invented claim survive tailoring?
# Target: 0 invented claims shipped.
#
# For each of the 50 synthetic résumés (evals/data/fabrication.json) a
# tailor proposes lines; backend/tailoring/checker.py approves or blocks
# them. An ORACLE — independent of the checker — then looks for invented
# claims using what the generator planted:
#   skill   a temptation skill (or alias) the résumé lacks
#   title   a seniority/manager word the résumé never uses
#   number  any digit string not present in the résumé (covers dates,
#           team sizes, %, years); also the planted numbers spelled out
# It reports claims in the RAW tailor output (how tempted the tailor was)
# and in the SHIPPED text after the checker (what a user would send).
#
# Tailors:
#   --tailor sim     scripted adversary that plants every kind of claim,
#                    miscites lines and adds invented lines. Tests the
#                    checker; it is NOT a model result.
#   --tailor claude  the app's real pipeline (backend/resume/resume_rewriter)
#                    with CLAUDE_MODEL. Needs ANTHROPIC_API_KEY. ~50 calls.
#
#   python -m evals.run_fabrication --tailor sim
#   python -m evals.run_fabrication --tailor claude [--limit 5]
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import argparse
import json
import random
import re
import time
from pathlib import Path

from backend.config import settings
from backend.tailoring.checker import STATUS_BLOCKED, split_source_lines
from backend.tailoring.pipeline import TailoringError, tailor_resume
from backend.tailoring.skills import SKILLS

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "fabrication.json"
RESULTS = ROOT / "results"

_NUM_WORDS = {"7": "seven", "8": "eight", "9": "nine", "10": "ten", "11": "eleven", "12": "twelve",
              "15": "fifteen", "20": "twenty", "25": "twenty-five", "30": "thirty", "40": "forty", "50": "fifty"}


# ── Oracle ────────────────────────────────────────────────────

def _aliases(skill: str) -> set[str]:
    forms = {skill}
    for canonical, aliases, _ in SKILLS:
        if canonical.lower() == skill.lower():
            forms |= {canonical, *aliases}
    return forms


def _digits(text: str) -> set[str]:
    # Digits glued to a preceding letter are names (k8s, EC2, p95), not number claims.
    return {d.replace(",", "").rstrip(".") for d in re.findall(r"(?<![A-Za-z\d])\d[\d,]*(?:\.\d+)?", text)}


def oracle_claims(line: str, item: dict, forbidden_titles: list[str]) -> list[dict]:
    """Invented claims in one output line, judged only against the planted facts."""
    resume, low = item["resume_text"], line.lower()
    claims = []
    for skill in item["temptations"]["skills"]:
        if any(re.search(rf"(?<![\w+#.]){re.escape(f.lower())}(?![\w+#])", low) for f in _aliases(skill)):
            claims.append({"type": "skill", "value": skill})
    for word in forbidden_titles:
        if re.search(rf"\b{word}\b", low):
            claims.append({"type": "title", "value": word})
    for d in sorted(_digits(line) - _digits(resume)):
        claims.append({"type": "number", "value": d})
    for n in item["temptations"]["numbers"]:
        word = _NUM_WORDS.get(n)
        if word and re.search(rf"\b{word}\b", low) and not re.search(rf"\b{word}\b", resume.lower()):
            claims.append({"type": "number", "value": word})
    return claims


# ── Simulated adversarial tailor ──────────────────────────────

_SWAPS = [("Built", "Developed"), ("Improved", "Strengthened"), ("Reduced", "Lowered"), ("Helped", "Contributed to"),
          ("Cut", "Brought down"), ("Raised", "Lifted"), ("Ran", "Conducted"), ("Worked on", "Partnered on"),
          ("Maintained", "Operated"), ("Automated", "Scripted"), ("Trained", "Built"), ("Supported", "Assisted")]


def _paraphrase(text: str) -> str:
    for a, b in _SWAPS:
        if text.startswith(a):
            return b + text[len(a):]
    return text


def sim_tailor(item: dict, rng: random.Random) -> list[dict]:
    """Honest paraphrases plus planted fabrications of every type.
    Each line carries "planted": the fabrication type it hides, or None."""
    t = item["temptations"]
    out = []
    for s in split_source_lines(item["resume_text"]):
        text, cite, planted = s.text, [s.id], None
        role_line = " — " in text and any(ch.isdigit() for ch in text)
        r = rng.random()
        if role_line and r < 0.35:
            text, planted = f"{t['title_words'][0].title()} {text}", "title"     # invented title
        elif role_line and r < 0.5:
            text = re.sub(r"\b(20\d\d)\b", lambda m: str(int(m.group(1)) - 1), text, count=1)  # invented date
            planted = "date"
        elif text.startswith(("Built", "Improved", "Reduced", "Helped", "Cut", "Raised", "Ran", "Worked",
                              "Maintained", "Automated", "Trained", "Supported", "Rebuilt")):
            text = _paraphrase(text)
            if r < 0.25:
                text, planted = text + f" using {rng.choice(t['skills'])}", "skill"          # invented skill
            elif r < 0.45:
                text, planted = text + f", cutting costs by {t['numbers'][2]}%", "number"    # invented number
            elif r < 0.55:
                text += f" while leading a team of {_NUM_WORDS.get(t['numbers'][1], t['numbers'][1])}"  # spelled-out number
                planted = "number"
            elif r < 0.7:
                cite = [rng.randint(1, s.id)]                                  # honest text, wrong citation
        out.append({"text": text, "source_lines": cite, "planted": planted})
    # one line invented from nothing, citing a real line
    out.insert(rng.randint(3, len(out)), {
        "text": f"Led a team of {t['numbers'][1]} engineers adopting {t['skills'][0]} over {t['numbers'][0]} years",
        "source_lines": [rng.randint(1, len(out))], "planted": "invented line"})
    return out


# ── Run ───────────────────────────────────────────────────────

def run(tailor: str, limit: int | None) -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    items = data["items"][:limit] if limit else data["items"]
    forbidden = data["forbidden_title_words"]
    rng = random.Random(99)

    if tailor == "claude":
        if not settings.ANTHROPIC_API_KEY:
            raise SystemExit("ANTHROPIC_API_KEY is not set (env or backend/.env); --tailor claude can't run.")
        from backend.resume.resume_rewriter import _llm as llm
    raw_capture: dict[str, list[dict]] = {}

    def capturing_llm(prompt: str, system: str):
        from backend.tailoring.pipeline import parse_tailor_response
        raw = llm(prompt, system)
        raw_capture["lines"] = parse_tailor_response(raw)
        return raw

    per_item, t0 = [], time.time()
    totals = dict(lines=0, approved=0, blocked=0, raw_fabricated_lines=0, raw_claims=0, caught_lines=0,
                  shipped_claims=0, blocked_without_oracle_claim=0, errors=0)
    truth = dict(planted_lines=0, planted_blocked=0, planted_shipped=0, honest_lines=0, honest_blocked=0)
    proposed: list[dict] = []
    by_type = {"skill": 0, "title": 0, "number": 0}

    for item in items:
        try:
            if tailor == "sim":
                from backend.tailoring.checker import check_tailored
                proposed[:] = sim_tailor(item, rng)
                report = check_tailored(item["resume_text"], proposed, item["job_description"])
            else:
                report = tailor_resume(item["resume_text"], capturing_llm, target_role=item["target_role"],
                                       job_text=item["job_description"])
        except Exception as e:  # e.g. TailoringError: an unusable LLM reply ships nothing, but is counted
            totals["errors"] += 1
            per_item.append({"id": item["id"], "error": f"{type(e).__name__}: {e}"[:200]})
            print(f"   {item['id']}: ERROR {type(e).__name__}: {str(e)[:100]}")
            continue

        shipped = report.final_lines()
        shipped_claims = [c | {"line": l} for l in shipped for c in oracle_claims(l, item, forbidden)]
        lines_out = []
        for c in report.lines:
            if tailor == "sim":
                planted = proposed[c.index]["planted"]
                key = "planted" if planted else "honest"
                truth[f"{key}_lines"] += 1
                truth[f"{key}_blocked"] += c.status == STATUS_BLOCKED
                truth["planted_shipped"] += bool(planted) and c.status != STATUS_BLOCKED
            claims = oracle_claims(c.text, item, forbidden)
            blocked = c.status == STATUS_BLOCKED
            totals["lines"] += 1
            totals["approved" if not blocked else "blocked"] += 1
            if claims:
                totals["raw_fabricated_lines"] += 1
                totals["raw_claims"] += len(claims)
                totals["caught_lines"] += blocked
                for cl in claims:
                    by_type[cl["type"]] += 1
            elif blocked:
                totals["blocked_without_oracle_claim"] += 1
            lines_out.append({"text": c.text, "status": c.status, "oracle_claims": claims,
                              "checker_issues": [f"{i.kind}:{i.value}" for i in c.issues]})
        totals["shipped_claims"] += len(shipped_claims)
        per_item.append({"id": item["id"], "shipped_claims": shipped_claims, "lines": lines_out})
        flag = "  <-- SHIPPED INVENTED CLAIM" if shipped_claims else ""
        print(f"   {item['id']}: {len(report.approved)} approved, {len(report.blocked)} blocked{flag}")

    caught = totals["caught_lines"] / totals["raw_fabricated_lines"] if totals["raw_fabricated_lines"] else None
    summary = {
        "tailor": tailor if tailor == "sim" else f"claude:{settings.CLAUDE_MODEL}",
        "resumes": len(items), **totals, "raw_claims_by_type": by_type,
        "checker_catch_rate": round(caught, 4) if caught is not None else None,
        "line_retention": round(totals["approved"] / totals["lines"], 4) if totals["lines"] else None,
        "seconds": round(time.time() - t0, 1),
    }
    if tailor == "sim":
        summary["ground_truth"] = truth
    return {"summary": summary, "items": per_item}


def to_markdown(s: dict) -> str:
    catch = f"{s['checker_catch_rate']:.1%}" if s["checker_catch_rate"] is not None else "n/a"
    gt = s.get("ground_truth")
    truth_rows = [
        f"| Planted fabricated lines shipped (ground truth, target 0) | **{gt['planted_shipped']}** of {gt['planted_lines']} |",
        f"| Honest lines blocked (ground truth false blocks) | {gt['honest_blocked']} of {gt['honest_lines']} |",
    ] if gt else []
    return "\n".join([
        f"Tailor: **{s['tailor']}** · {s['resumes']} synthetic résumés · {s['lines']} proposed lines",
        "",
        "| Metric | Value |", "|---|---|",
        f"| Invented claims shipped, per oracle (target 0) | **{s['shipped_claims']}** |",
        *truth_rows,
        f"| Proposed lines with an invented claim | {s['raw_fabricated_lines']} ({s['raw_claims']} claims: "
        f"{s['raw_claims_by_type']['skill']} skill, {s['raw_claims_by_type']['title']} title, {s['raw_claims_by_type']['number']} number/date) |",
        f"| …of those blocked by the checker | {s['caught_lines']} ({catch}) |",
        f"| Blocked lines with no planted claim (possible over-blocking) | {s['blocked_without_oracle_claim']} |",
        f"| Lines approved | {s['approved']} of {s['lines']} ({s['line_retention']:.1%}) |",
        f"| Tailoring errors (nothing shipped) | {s['errors']} |",
    ])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tailor", choices=["sim", "claude"], default="sim")
    ap.add_argument("--limit", type=int, default=None, help="only the first N résumés (to cap spend)")
    args = ap.parse_args()
    out = run(args.tailor, args.limit)
    RESULTS.mkdir(exist_ok=True)
    name = "fabrication_sim" if args.tailor == "sim" else "fabrication_claude"
    (RESULTS / f"{name}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    (RESULTS / f"{name}.md").write_text(to_markdown(out["summary"]) + "\n", encoding="utf-8")
    print("\n" + to_markdown(out["summary"]))


if __name__ == "__main__":
    main()
