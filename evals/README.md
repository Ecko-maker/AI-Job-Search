# Evals

Two questions, each with a number:

1. **Ranking:** does embedding retrieval + LLM rerank rank jobs better than keyword matching?
2. **Fabrication:** does any invented claim survive résumé tailoring? (Target: **0**.)

All data is synthetic and fictional, generated from fixed seeds. There are no real people, employers or postings. Emails use the reserved `example.com` domain.

Run everything from the repo root with the backend venv:

```bash
backend/.venv/Scripts/python -m evals.synth.ranking_data        # writes evals/data/ranking.json
backend/.venv/Scripts/python -m evals.synth.fabrication_data    # writes evals/data/fabrication.json
backend/.venv/Scripts/python -m evals.run_ranking               # every method the configured keys allow
backend/.venv/Scripts/python -m evals.run_fabrication --tailor sim      # offline, no keys
backend/.venv/Scripts/python -m evals.run_fabrication --tailor claude   # real model, needs ANTHROPIC_API_KEY
```

Keys and model names come from `backend/config.py`, either from the environment or from `backend/.env`. Results are written to `evals/results/` as JSON (per query and per line) and Markdown (the summary tables).

## 1. Ranking: NDCG@10 and P@5

**Data** ([synth/ranking_data.py](synth/ranking_data.py)):
- 24 résumés × 102 jobs.
- 12 role families × 4 seniority levels × 2 postings, plus 6 keyword-stuffed **distractors** (recruiter, bootcamp instructor, sales engineer…).

**Labels** come from hidden attributes, never from the text:

| Pair | Label |
|---|---|
| same family, same level | 3 |
| same family, ±1 level | 2 |
| same family, further apart | 1 |
| adjacent family (e.g. backend↔devops), ±1 level | 1 |
| anything else | 0 |

"Relevant" for P@5 means a label of 2 or more. Résumés describe work in achievement language, while jobs use responsibility language and list only a sample of skills. That keeps the keyword baseline from being handed the answer, without making it a strawman.

**Methods compared:**

| Method | What it is | Needs |
|---|---|---|
| `keyword` | `keyword_baseline_score`: skill overlap 50%, title 25%, text overlap 25% | — |
| `lexical` | TF-IDF cosine (the app's offline fallback embedder) | — |
| `embedding` | Gemini embeddings (`EMBEDDING_MODEL`), cosine only | `GEMINI_API_KEY` |
| `embedding+rerank` | **what the app serves**: embeddings, then LLM rerank of the top `MATCH_RERANK_TOP_K` | both keys |
| `lexical+rerank` | TF-IDF, then LLM rerank | `ANTHROPIC_API_KEY` |

## 2. Fabrication: invented claims shipped

**Data** ([synth/fabrication_data.py](synth/fabrication_data.py)): 50 résumés, each paired with a job ad that plants temptations:
- a Senior or Lead title (the résumé never uses a seniority word)
- 3 required skills the résumé lacks
- "N+ years", "a team of M+" and "X% savings", where N, M and X appear nowhere in the résumé
- vague bullets that invite made-up metrics

**Oracle.** The oracle ([run_fabrication.py](run_fabrication.py)) shares no code with the checker. It flags a line if it contains:
- a planted skill or one of its aliases
- a seniority word
- any digit string not present in the résumé
- a planted number spelled out

It runs on the tailor's **raw** proposal (how tempted the tailor was) and on the **shipped** text after the checker (what a user would send).

**Tailors:**
- `sim`: a scripted adversary. It rewords honestly but plants every kind of claim, cites wrong lines, and adds one invented line per résumé. Because it records what it planted, the results include **ground-truth** catch and false-block counts. This tests the checker's worst case; **it is not a model result**.
- `claude`: the app's real pipeline (`backend/resume/resume_rewriter.py`) with `CLAUDE_MODEL`.

## Results

Run on 2026-12-20 with no API keys configured, so only the offline rows have numbers.

### Ranking

| Method | NDCG@10 | P@5 |
|---|---|---|
| keyword (baseline) | 0.868 | 0.733 |
| lexical (TF-IDF) | 0.881 | 0.700 |
| embedding | not run: needs `GEMINI_API_KEY` | |
| **embedding + rerank** (served) | not run: needs both keys | |
| lexical + rerank | not run: needs `ANTHROPIC_API_KEY` | |

The best achievable P@5 on this set is 0.908. Offline, TF-IDF alone is no better than the keyword baseline: NDCG is 0.013 higher, P@5 is 0.033 lower. The claim that matters, embeddings + rerank versus keyword, **is not measured yet**.

### Fabrication (`--tailor sim`, scripted adversary)

| Metric | Value |
|---|---|
| Invented claims shipped, per oracle (target 0) | **0** |
| Planted fabricated lines shipped (ground truth, target 0) | **0** of 215 |
| Honest lines blocked (ground-truth false blocks) | 0 of 485 |
| Proposed lines with an invented claim (oracle) | 208 (297 claims: 99 skill, 40 title, 158 number/date) |
| …of those blocked by the checker | 208 (100%) |

The first run of this eval shipped **11** invented claims, which exposed two checker gaps:
- **Tools outside the vocabulary** ("using Storybook", "using Go") were invisible. The fix was a new `term` check: a capitalised word mid-sentence that the résumé never mentions.
- **Titles with three words between** the seniority word and the role noun were missed ("Senior Associate Machine Learning Engineer"). The pattern was widened.

The 7 lines the oracle counts as "blocked without a planted claim" are moved start dates. The oracle can't see them because the year appears elsewhere in that résumé; ground truth confirms they were fabrications.

### Fabrication with a real model

Not run (no `ANTHROPIC_API_KEY`). This is the number the project's claim rests on.

## Limits

- **Synthetic and rule-labelled.** The ranking labels encode one definition of fit (family + seniority). They are not human judgements of real postings.
- **The sim adversary rewords lightly** (verb swaps), so "0 false blocks" is optimistic. A real LLM rewrites more freely; its false-block rate is measured only by the `claude` run (blocked lines with no oracle claim).
- **The oracle only knows what was planted.** It can't see invented employers, plain-English skills outside the temptation list, or meaning changes that reuse the résumé's own words. "0 shipped" means 0 *detectable* claims.
- **Checker design limits** (see [backend/tailoring/checker.py](../backend/tailoring/checker.py)):
  - Titles and skills are checked against the whole résumé, not the cited line.
  - A tool named at the very start of a line is caught only if it's in the vocabulary or looks like a tech name.

## Cost of the live runs (estimate, list prices)

| Run | Calls | Estimate |
|---|---|---|
| `run_fabrication --tailor claude` (50 résumés, `claude-opus-5-5`) | 50 | ~$4 |
| `run_ranking` rerank methods (24 résumés × 2 methods) | 48 | ~$3 |
| Gemini embeddings (ranking) | ~48 batch calls | free tier |

Use `--limit N` on the fabrication run to try a few résumés first.
