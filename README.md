# Job matching and résumé tailoring that check their own work

**Live demo: _coming soon_ — `[DEMO_URL]`** <!-- TODO: replace with the deployed URL -->

Most AI job tools hand you a score with no reason behind it and a "tailored" résumé that quietly picks up skills you don't have. This one is built the other way round:

1. **Job matching that explains every score.** Jobs are retrieved by embedding similarity, then the top 10 are reranked by an LLM that returns a 0–100 score **and the reason for it**: the résumé evidence it found and the main gap. When a step fails, the score says so instead of guessing.
2. **Résumé tailoring that can't invent anything.** The LLM rewrites your résumé line by line, citing which original lines each new line comes from. A deterministic checker then **blocks any line that adds a skill, title, number, date or tool your résumé doesn't support**, shows you why, and keeps your original wording in its place.
3. **Evals instead of adjectives.** A ranking eval (NDCG@10 and precision@5 against a keyword baseline) and a fabrication eval (50 synthetic résumés with planted temptations, target **0** invented claims shipped), plus 177 unit tests.

## Results

From [`evals/`](evals/README.md), on synthetic data only (no real people). Rows marked *not run* need API keys and haven't been measured yet. They are not estimates.

**Ranking** (24 résumés × 102 jobs, graded 0–3; the best possible P@5 on this set is 0.908)

| Method | NDCG@10 | P@5 |
|---|---|---|
| Keyword baseline | 0.868 | 0.733 |
| TF-IDF embeddings (offline fallback) | 0.881 | 0.700 |
| Gemini embeddings | *not run* | *not run* |
| **Embeddings + LLM rerank (what the app serves)** | ***not run*** | ***not run*** |

**Fabrication** (50 résumés; each job ad pushes for a senior title, 3 missing skills, and years, team sizes and percentages the candidate doesn't have)

| Tailor | Invented claims shipped | Planted lines blocked | Honest lines blocked |
|---|---|---|---|
| Scripted adversary (tests the checker; not a model) | **0** | 215 / 215 | 0 / 485 |
| `claude-opus-5-5` through the app's pipeline | ***not run*** | — | — |

The first run of the fabrication eval shipped **11** invented claims. They were tools outside the skills vocabulary ("using Storybook") and a long title ("Senior Associate Machine Learning Engineer"). Both gaps are fixed and now covered by regression tests. See [evals/README.md](evals/README.md) for method, limits and cost (about $7 for the live runs).

## Architecture

```mermaid
flowchart LR
    R[Résumé] --> E1
    J[Job postings] --> E1
    subgraph Matching["Job matching · backend/matching"]
        E1["Embed<br/>Gemini · TF-IDF fallback"] --> S["Rank by cosine similarity"]
        S -->|top K| LR["LLM rerank<br/>score + reason per job"]
        LR --> V1["Validate output<br/>unknown ids · bad scores · empty reasons dropped"]
    end
    V1 --> M["Match score + reason<br/>+ similarity, method, skills"]

    R --> N["Number source lines<br/>L1 … Ln"]
    JD[Job ad] --> T
    subgraph Tailoring["Checked tailoring · backend/tailoring"]
        N --> T["LLM proposes lines<br/>each cites L#"]
        T --> C{"Checker"}
        C -->|"maps to source,<br/>claims supported"| A[Approved line]
        C -->|"unmapped · number · date ·<br/>skill · title · new term"| B["Blocked + reasons<br/>original line kept"]
    end
    A --> O[Tailored résumé]
    B --> O

    subgraph Evals["evals/ · tests/"]
        EV1["Ranking eval<br/>NDCG@10 · P@5 vs keyword"]
        EV2["Fabrication eval<br/>independent oracle · target 0"]
    end
    M -.measured by.-> EV1
    O -.measured by.-> EV2
```

**What the checker enforces.** A tailored line must share at least 40% of its content words with the source lines it cites. If the citation is wrong, the checker finds the real source.

| Claim | Must appear in |
|---|---|
| Numbers (40%, $1.2M = $1,200,000, 3x, "five") | the cited lines |
| Dates (years, month + year, quarters) | the cited lines |
| Skills (vocabulary with aliases, tech-looking tokens, skills the job ad asks for) | anywhere in the résumé |
| Titles | anywhere in the résumé |
| Capitalised terms (tools, employers, certifications) | anywhere in the résumé |

Numbers and dates are checked against the cited lines because a real number moved onto a different achievement is still a false claim. Source: [backend/tailoring/checker.py](backend/tailoring/checker.py).

**Models** come from env vars and are set only in [backend/config.py](backend/config.py):

| Setting | Default | Used for |
|---|---|---|
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | free tier |
| `CLAUDE_MODEL` | `claude-opus-5-5` | premium and own-key tiers |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | match embeddings |

## Run it

There are two entry points:

| | Stack | Needs |
|---|---|---|
| **Quick demo** | FastAPI (`backend/spec_main.py`) + Streamlit | Python only; no database or auth |
| **Full app** | FastAPI (`backend/main.py`) + Next.js + Postgres | Supabase (or any Postgres), OAuth optional |

**Quick demo** (Python 3.10+, from the repo root):

```bash
cd backend && python -m venv .venv && .venv/Scripts/activate   # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt && cd ..
cp backend/.env.template backend/.env   # add ANTHROPIC_API_KEY (tailoring, rerank) and GEMINI_API_KEY (embeddings)
uvicorn backend.spec_main:app --port 8001
streamlit run frontend/app.py           # in a second terminal (needs: pip install streamlit)
```

Without keys the app still runs. Matching falls back to TF-IDF, and each score's reason says the LLM rerank was unavailable. Résumé parsing and tailoring need `ANTHROPIC_API_KEY`.

**Full app:**
1. `cd backend && uvicorn main:app --port 8000`. In development it starts without a database, and `/health` reports `degraded`.
2. Run [supabase/schema.sql](supabase/schema.sql) on a new database, or [supabase/migrations/](supabase/migrations/) on an existing one.
3. `cd frontend && cp .env.local.template .env.local && npm install && npm run dev`.

**Tests and evals:**

```bash
backend/.venv/Scripts/python -m pytest                                 # 177 tests, no network
backend/.venv/Scripts/python -m evals.run_ranking                      # methods your keys allow
backend/.venv/Scripts/python -m evals.run_fabrication --tailor sim     # offline adversary
backend/.venv/Scripts/python -m evals.run_fabrication --tailor claude  # real model (~$4)
```

## Experimental features

These features are **off by default**: salary negotiation, LinkedIn optimizer, cold email, referral finder, job alerts, cover letter and gap analysis. They aren't evaluated, the tailoring checker doesn't cover their output, and some are known to be broken (alerts, cover letter and gap analysis call methods that don't exist yet). With the flags off, their API routes aren't registered and their pages show a notice.

```bash
ENABLE_EXPERIMENTAL=true                 # backend/.env
NEXT_PUBLIC_ENABLE_EXPERIMENTAL=true     # frontend/.env.local
```

Also outside the core, and not evaluated: interview prep, company research, application tracker and analytics.

## Project layout

```
backend/
  matching/         embeddings + LLM rerank → score + reason (pure, no project imports)
  tailoring/        claim extraction, checker, tailor → check pipeline
  config.py         every setting and model name, from env
  features.py       core vs experimental routers, ENABLE_EXPERIMENTAL guard
  main.py           full app (auth, Postgres, tiers: Gemini free / Claude premium / own key)
  spec_main.py      standalone demo API (no DB)
  routers/ services/ models/ middleware/
evals/              datasets (synthetic), ranking + fabrication runners, results
tests/              pytest suite
frontend/           Next.js app (app/dashboard/(experimental)/ = flagged pages) + Streamlit demo (app.py, pages/)
supabase/           schema + migrations
```

## Known limits

- **Synthetic, rule-labelled data.** The evals use synthetic data with rule-based labels, not human judgements of real postings.
- **The headline comparison is still open.** Embeddings + rerank versus keywords hasn't been measured yet; see the table above.
- **Checker scope.** Titles and skills are checked against the whole résumé, not the cited line. A tool named as the very first word of a line is caught only if it's in the vocabulary or looks like a tech name.
- **What "0 shipped" means.** The fabrication oracle only knows the temptations it planted, so "0 shipped" means 0 *detectable* invented claims.

## License

MIT
