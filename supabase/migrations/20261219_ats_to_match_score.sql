-- Replace the "ATS score" columns with match scores (embeddings + LLM rerank).
--
-- Old ats_* values came from a different, LLM-only rubric, so they are dropped
-- rather than renamed: relabelling them as match scores would misstate them.
-- Jobs and résumés themselves are untouched; re-run a search to score again.

BEGIN;

ALTER TABLE resumes DROP COLUMN IF EXISTS ats_score;
ALTER TABLE resumes DROP COLUMN IF EXISTS ats_breakdown;

DROP INDEX IF EXISTS idx_jobs_ats_score;
ALTER TABLE jobs DROP COLUMN IF EXISTS ats_score;
ALTER TABLE jobs DROP COLUMN IF EXISTS ats_breakdown;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS match_score   FLOAT;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS match_details JSONB;
CREATE INDEX IF NOT EXISTS idx_jobs_match_score ON jobs(match_score DESC NULLS LAST);

COMMIT;
