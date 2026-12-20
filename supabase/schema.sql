-- supabase/schema.sql
-- ─────────────────────────────────────────────────────────────
-- Run this in your Supabase SQL editor to set up the database.
-- Dashboard → SQL Editor → New Query → paste → Run
-- ─────────────────────────────────────────────────────────────

-- ── Extensions ───────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ── Enums ────────────────────────────────────────────────────
CREATE TYPE user_tier AS ENUM ('free', 'premium', 'own_key');
CREATE TYPE app_status AS ENUM ('saved','applied','interview','offer','rejected','withdrawn');
CREATE TYPE job_source AS ENUM ('remoteok','weworkremotely','adzuna','themuse','manual');

-- ══════════════════════════════════════════════════════════════
-- USERS
-- ══════════════════════════════════════════════════════════════
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               TEXT UNIQUE NOT NULL,
    name                TEXT,
    avatar_url          TEXT,
    hashed_password     TEXT,
    google_id           TEXT UNIQUE,
    github_id           TEXT UNIQUE,

    -- AI tier
    tier                user_tier NOT NULL DEFAULT 'free',
    own_claude_key      TEXT,      -- store encrypted in production

    -- Daily usage counters
    daily_resume_ops    INTEGER DEFAULT 0,
    daily_job_scoring   INTEGER DEFAULT 0,
    daily_interview_ops INTEGER DEFAULT 0,
    daily_research_ops  INTEGER DEFAULT 0,
    daily_other_ops     INTEGER DEFAULT 0,
    usage_reset_at      TIMESTAMPTZ,

    -- Account
    is_active           BOOLEAN DEFAULT true,
    is_verified         BOOLEAN DEFAULT false,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    last_login_at       TIMESTAMPTZ
);

-- ══════════════════════════════════════════════════════════════
-- RESUMES
-- ══════════════════════════════════════════════════════════════
CREATE TABLE resumes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename        TEXT NOT NULL,
    file_url        TEXT,
    raw_text        TEXT,
    parsed_json     JSONB,
    rewritten_text  TEXT,
    is_active       BOOLEAN DEFAULT true,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ══════════════════════════════════════════════════════════════
-- JOBS
-- ══════════════════════════════════════════════════════════════
CREATE TABLE jobs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    external_id     TEXT,
    source          job_source DEFAULT 'manual',
    title           TEXT NOT NULL,
    company         TEXT NOT NULL,
    location        TEXT,
    is_remote       BOOLEAN DEFAULT false,
    job_type        TEXT,
    salary_min      INTEGER,
    salary_max      INTEGER,
    salary_currency TEXT DEFAULT 'USD',
    description     TEXT,
    apply_url       TEXT NOT NULL,
    posted_at       TIMESTAMPTZ,
    match_score     FLOAT,          -- 0-100 from LLM rerank; NULL if not reranked
    match_details   JSONB,          -- reason, embedding similarity, skills, method
    fetched_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ══════════════════════════════════════════════════════════════
-- APPLICATIONS (TRACKER)
-- ══════════════════════════════════════════════════════════════
CREATE TABLE applications (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id          UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    resume_id       UUID REFERENCES resumes(id) ON DELETE SET NULL,
    status          app_status NOT NULL DEFAULT 'saved',
    applied_at      TIMESTAMPTZ,
    notes           TEXT,
    cover_letter    TEXT,
    tailored_resume TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ══════════════════════════════════════════════════════════════
-- INTERVIEWS
-- ══════════════════════════════════════════════════════════════
CREATE TABLE interviews (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id    UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    scheduled_at      TIMESTAMPTZ,
    format            TEXT,           -- video | phone | onsite
    round             INTEGER DEFAULT 1,
    location_or_link  TEXT,
    interviewer       TEXT,
    outcome           TEXT,           -- passed | failed | pending
    prep_questions    JSONB,
    thank_you_sent    BOOLEAN DEFAULT false,
    thank_you_letter  TEXT,
    created_at        TIMESTAMPTZ DEFAULT NOW()
);

-- ══════════════════════════════════════════════════════════════
-- JOB ALERTS
-- ══════════════════════════════════════════════════════════════
CREATE TABLE job_alerts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    keywords        TEXT NOT NULL,
    location        TEXT,
    email           TEXT NOT NULL,
    is_active       BOOLEAN DEFAULT true,
    last_run_at     TIMESTAMPTZ,
    frequency       TEXT DEFAULT 'daily',
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ══════════════════════════════════════════════════════════════
-- INDEXES
-- ══════════════════════════════════════════════════════════════
CREATE INDEX idx_resumes_user     ON resumes(user_id);
CREATE INDEX idx_jobs_user        ON jobs(user_id);
CREATE INDEX idx_jobs_match_score ON jobs(match_score DESC NULLS LAST);
CREATE INDEX idx_apps_user        ON applications(user_id);
CREATE INDEX idx_apps_status      ON applications(status);
CREATE INDEX idx_interviews_app   ON interviews(application_id);
CREATE INDEX idx_alerts_user      ON job_alerts(user_id);
CREATE INDEX idx_alerts_active    ON job_alerts(is_active) WHERE is_active = true;

-- ══════════════════════════════════════════════════════════════
-- UPDATED_AT TRIGGER
-- ══════════════════════════════════════════════════════════════
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_updated_at        BEFORE UPDATE ON users        FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER resumes_updated_at      BEFORE UPDATE ON resumes      FOR EACH ROW EXECUTE FUNCTION update_updated_at();
CREATE TRIGGER applications_updated_at BEFORE UPDATE ON applications FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ══════════════════════════════════════════════════════════════
-- ROW LEVEL SECURITY (RLS)
-- Users can only see and modify their own data
-- ══════════════════════════════════════════════════════════════
ALTER TABLE users        ENABLE ROW LEVEL SECURITY;
ALTER TABLE resumes      ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs         ENABLE ROW LEVEL SECURITY;
ALTER TABLE applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviews   ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_alerts   ENABLE ROW LEVEL SECURITY;

-- Users
CREATE POLICY "users_own_data"   ON users        FOR ALL USING (id = auth.uid());

-- Resumes
CREATE POLICY "resumes_own_data" ON resumes      FOR ALL USING (user_id = auth.uid());

-- Jobs
CREATE POLICY "jobs_own_data"    ON jobs         FOR ALL USING (user_id = auth.uid());

-- Applications
CREATE POLICY "apps_own_data"    ON applications FOR ALL USING (user_id = auth.uid());

-- Interviews (via application)
CREATE POLICY "interviews_own"   ON interviews   FOR ALL
    USING (application_id IN (SELECT id FROM applications WHERE user_id = auth.uid()));

-- Alerts
CREATE POLICY "alerts_own_data"  ON job_alerts   FOR ALL USING (user_id = auth.uid());

-- ══════════════════════════════════════════════════════════════
-- DAILY USAGE RESET FUNCTION (call via cron job)
-- ══════════════════════════════════════════════════════════════
CREATE OR REPLACE FUNCTION reset_daily_usage()
RETURNS void AS $$
BEGIN
    UPDATE users SET
        daily_resume_ops    = 0,
        daily_job_scoring   = 0,
        daily_interview_ops = 0,
        daily_research_ops  = 0,
        daily_other_ops     = 0,
        usage_reset_at      = NOW()
    WHERE usage_reset_at IS NULL
       OR usage_reset_at < NOW() - INTERVAL '24 hours';
END;
$$ LANGUAGE plpgsql;
