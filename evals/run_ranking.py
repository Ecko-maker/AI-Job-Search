# evals/run_ranking.py
# ─────────────────────────────────────────────────────────────
# Ranking eval: NDCG@10 and precision@5 on the labeled synthetic set
# (evals/data/ranking.json), comparing:
#
#   keyword            backend.job_search.keyword_baseline_score
#   lexical            TF-IDF embeddings only (offline fallback embedder)
#   embedding          Gemini embeddings only           [needs GEMINI_API_KEY]
#   embedding+rerank   Gemini embeddings + Claude rerank [needs both keys]
#   lexical+rerank     TF-IDF + Claude rerank           [needs ANTHROPIC_API_KEY]
#
# Methods whose keys are missing are skipped and reported as such.
#
#   python -m evals.run_ranking                 # all methods the keys allow
#   python -m evals.run_ranking --methods keyword,lexical
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from backend.config import settings
from backend.job_search import keyword_baseline_score
from backend.matching.embeddings import gemini_embedder
from backend.matching.pipeline import rank_jobs
from backend.matching.scoring import lexical_embed
from backend.utils.llm_client import call_llm
from evals.metrics import ndcg_at_k, precision_at_k, summarize

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "ranking.json"
RESULTS = ROOT / "results"
K_NDCG, K_P = 10, 5
ORDER_SEED = 7  # shuffle job order per résumé so ties can't ride on list order


def _claude(prompt: str, system: str) -> dict:
    return call_llm(prompt, system=system, max_tokens=settings.CLAUDE_MAX_TOKENS)


def method_specs() -> dict[str, dict]:
    has_gemini, has_claude = bool(settings.GEMINI_API_KEY), bool(settings.ANTHROPIC_API_KEY)
    gem = gemini_embedder(settings.GEMINI_API_KEY, settings.EMBEDDING_MODEL) if has_gemini else None
    return {
        "keyword": dict(available=True),
        "lexical": dict(available=True, embed=lexical_embed, name="lexical-tfidf", rerank=None),
        "embedding": dict(available=has_gemini, embed=gem, name=f"gemini:{settings.EMBEDDING_MODEL}", rerank=None,
                          missing="GEMINI_API_KEY"),
        "embedding+rerank": dict(available=has_gemini and has_claude, embed=gem, name=f"gemini:{settings.EMBEDDING_MODEL}",
                                 rerank=_claude, missing="GEMINI_API_KEY and ANTHROPIC_API_KEY"),
        "lexical+rerank": dict(available=has_claude, embed=lexical_embed, name="lexical-tfidf", rerank=_claude,
                               missing="ANTHROPIC_API_KEY"),
    }


def rank(method: str, spec: dict, resume: dict, jobs: list[dict]) -> list[str]:
    """Job ids, best first."""
    if method == "keyword":
        scored = [(keyword_baseline_score(j, resume), i) for i, j in enumerate(jobs)]
        return [jobs[i]["id"] for _, i in sorted(scored, key=lambda p: (-p[0], p[1]))]
    results = rank_jobs(resume["raw_text"], jobs, embed=spec["embed"], embedder_name=spec["name"],
                        rerank_call=spec["rerank"], top_k=settings.MATCH_RERANK_TOP_K)
    if spec["rerank"] and any(r.method == "embedding_only" for r in results[: settings.MATCH_RERANK_TOP_K]):
        print(f"   ! rerank fell back to embedding-only for {resume['id']}: {results[0].reason[:90]}")
    return [r.job_id for r in results]


def run(methods: list[str]) -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    specs = method_specs()
    out = {"dataset": {"resumes": len(data["resumes"]), "jobs": len(data["jobs"]), "seed": data["seed"]},
           "k": {"ndcg": K_NDCG, "precision": K_P}, "config": {
               "embedding_model": settings.EMBEDDING_MODEL, "claude_model": settings.CLAUDE_MODEL,
               "rerank_top_k": settings.MATCH_RERANK_TOP_K}, "methods": {}}

    for method in methods:
        spec = specs[method]
        if not spec["available"]:
            out["methods"][method] = {"skipped": f"needs {spec['missing']}"}
            print(f"-- {method}: skipped (needs {spec['missing']})")
            continue
        t0, per_query = time.time(), []
        for resume in data["resumes"]:
            jobs = list(data["jobs"])
            random.Random(f"{ORDER_SEED}-{resume['id']}").shuffle(jobs)
            labels = data["labels"][resume["id"]]
            ranked = [labels[jid] for jid in rank(method, spec, resume, jobs)]
            best = sorted(labels.values(), reverse=True)
            per_query.append({"resume": resume["id"], "p@5_ceiling": precision_at_k(best, K_P),
                              "ndcg@10": ndcg_at_k(ranked, K_NDCG, list(labels.values())),
                              "p@5": precision_at_k(ranked, K_P)})
        summary = summarize(per_query, ("ndcg@10", "p@5", "p@5_ceiling"))
        out["methods"][method] = {**summary, "seconds": round(time.time() - t0, 1), "per_query": per_query}
        print(f"-- {method:17} NDCG@10={summary['ndcg@10']:.3f}  P@5={summary['p@5']:.3f}")
    return out


def to_markdown(out: dict) -> str:
    rows = ["| Method | NDCG@10 | P@5 |", "|---|---|---|"]
    ceiling = next((r["p@5_ceiling"] for r in out["methods"].values() if "p@5_ceiling" in r), None)
    for m, r in out["methods"].items():
        rows.append(f"| {m} | {r['ndcg@10']:.3f} | {r['p@5']:.3f} |" if "skipped" not in r
                    else f"| {m} | not run ({r['skipped']}) | |")
    d = out["dataset"]
    note = f" Best achievable P@5 on this set: {ceiling:.3f}." if ceiling is not None else ""
    return "\n".join(rows) + f"\n\n{d['resumes']} synthetic résumés × {d['jobs']} jobs, seed {d['seed']}.{note}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--methods", default="keyword,lexical,embedding,embedding+rerank,lexical+rerank")
    args = ap.parse_args()
    out = run([m.strip() for m in args.methods.split(",") if m.strip()])
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "ranking.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (RESULTS / "ranking.md").write_text(to_markdown(out) + "\n", encoding="utf-8")
    print("\n" + to_markdown(out))


if __name__ == "__main__":
    main()
