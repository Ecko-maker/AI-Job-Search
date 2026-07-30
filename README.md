# 🚀 Job Search Assistant

An AI-powered career companion built with Next.js 15 + FastAPI + Claude AI + Gemini AI.

---

## Features

| Feature | Description |
|---------|-------------|
| 📄 Résumé Intelligence | Parse, ATS score, rewrite, tailor, cover letter, gap analysis |
| 🔍 Job Hunter | ATS-filtered job search — only shows 90+ matches |
| 🎯 Interview Prep | Questions, STAR answers, mock interview, thank-you letters |
| 🏢 Company Research | Culture, news, red flags, talking points (live web search on Premium) |
| 💼 LinkedIn Optimizer | Rewrite profile for recruiter visibility |
| 💰 Salary Negotiation | Analyse offers + word-for-word negotiation scripts |
| 📧 Cold Email Generator | 3 personalised outreach versions |
| 🔔 Job Alerts | Daily email with ATS ≥ 90 matches |
| 🤝 Referral Finder | Find connections + outreach scripts |
| 🗂️ Application Tracker | Kanban board for every application |
| 📊 Analytics Dashboard | Response rates, skills gap, pipeline funnel |
| ⚙️ Settings | Switch AI tiers, add own Claude key |

---

## AI Tiers

| Mode | AI | Cost to User | Cost to You |
|------|----|-------------|-------------|
| 🆓 Free | Gemini 1.5 Flash | $0 | $0 (free API) |
| ⭐ Premium | Claude Sonnet 4 | $0 (for now) | ~$3-5/user/month |
| 🔑 Own Key | Claude Sonnet 4 | ~$0.30/session | $0 |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15 + TypeScript + Tailwind CSS |
| UI Components | shadcn/ui + Lucide + Recharts |
| State | Zustand |
| Backend | FastAPI + Python 3.11 |
| Database | PostgreSQL (Supabase) |
| Auth | Auth.js v5 (Google + GitHub + Email) |
| AI Free | Google Gemini 1.5 Flash |
| AI Premium | Anthropic Claude Sonnet 4 |
| Email | Resend |
| Deploy Frontend | Vercel |
| Deploy Backend | Railway |

---

## Quick Start (Local)

### Prerequisites
- Node.js 20+
- Python 3.11+
- A Supabase account (free) — https://supabase.com
- A Gemini API key (free) — https://aistudio.google.com/app/apikey

### 1 — Clone and set up backend

```bash
cd backend
cp .env.template .env
# Edit .env and fill in your keys (minimum: DATABASE_URL, GEMINI_API_KEY)

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload --port 8000
```

### 2 — Set up database

1. Create a free project at https://supabase.com
2. Go to SQL Editor → New Query
3. Paste the contents of `supabase/schema.sql` and run it
4. Copy your database URL from Project Settings → Database

### 3 — Set up frontend

```bash
cd frontend
cp .env.local.template .env.local
# Edit .env.local — minimum: NEXT_PUBLIC_API_URL, AUTH_SECRET

npm install
npm run dev
```

### 4 — Open the app

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

---

## Deploy to Production (Free)

### Backend → Railway

1. Push code to GitHub (private repo is fine)
2. Go to https://railway.app → New Project → Deploy from GitHub
3. Select the `backend` folder
4. Add all environment variables from `.env.template`
5. Railway auto-deploys on every push

### Frontend → Vercel

1. Go to https://vercel.com → New Project → Import from GitHub
2. Select the `frontend` folder
3. Add environment variables:
   - `NEXT_PUBLIC_API_URL` = your Railway backend URL
   - `AUTH_SECRET` = random 32-char string
   - `AUTH_GOOGLE_ID` + `AUTH_GOOGLE_SECRET` (optional)
   - `AUTH_GITHUB_ID` + `AUTH_GITHUB_SECRET` (optional)
4. Vercel auto-deploys on every push

### Total cost: $0/month

```
Vercel (frontend):     Free tier
Railway (backend):     Free $5 credit/month
Supabase (database):   Free tier (500MB)
Gemini API:            Free tier (1500 req/day)
Resend (email):        Free tier (3000 emails/month)
```

---

## Docker (Alternative)

```bash
# Copy env files first
cp backend/.env.template backend/.env
cp frontend/.env.local.template frontend/.env.local
# Fill in your values

# Run everything
docker compose up --build

# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
```

---

## Project Structure

```
job-search-assistant/
├── backend/
│   ├── main.py              FastAPI entry point (all routers registered)
│   ├── config.py            All settings from environment
│   ├── database.py          Async PostgreSQL via SQLAlchemy
│   ├── models/
│   │   ├── user.py          User model (tier, usage counters)
│   │   └── models.py        Resume, Job, Application, Interview, Alert models
│   ├── middleware/
│   │   ├── auth.py          JWT authentication
│   │   └── rate_limit.py    Per-tier daily limits
│   ├── services/
│   │   ├── ai/
│   │   │   ├── router.py    3-mode AI router (free/premium/own-key)
│   │   │   ├── gemini.py    Gemini client (free tier)
│   │   │   └── claude.py    Claude client (premium + own key)
│   │   ├── resume_parser.py PDF/DOCX text extraction
│   │   └── job_fetcher.py   Multi-source job aggregator
│   └── routers/
│       ├── auth.py          Signup, login, OAuth, key management
│       ├── resume.py        Upload, parse, rewrite, tailor (streaming)
│       ├── jobs.py          Search, score, save to tracker
│       ├── interview.py     Prep pack, STAR, mock, thank-you letters
│       ├── research.py      Company research (web search on premium)
│       ├── tracker.py       Application CRUD + interview logging
│       ├── analytics.py     Dashboard data aggregation
│       ├── linkedin.py      Profile optimizer
│       ├── salary.py        Offer analysis + negotiation scripts
│       ├── cold_email.py    Outreach generator
│       ├── alerts.py        Job alert CRUD + email runner
│       └── referrals.py     Referral strategy generator
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx              Landing page
│   │   ├── auth/login/page.tsx   Login
│   │   ├── auth/signup/page.tsx  Signup
│   │   └── dashboard/
│   │       ├── layout.tsx         Sidebar + auth guard
│   │       ├── page.tsx           Dashboard home
│   │       ├── resume/            Résumé intelligence (8 tabs)
│   │       ├── jobs/              Job hunter (search + manual + saved)
│   │       ├── interview/         Interview prep (6 tabs + thank-you)
│   │       ├── research/          Company research (6 tabs)
│   │       ├── linkedin/          LinkedIn optimizer
│   │       ├── salary/            Salary negotiation
│   │       ├── cold-email/        Cold email generator
│   │       ├── alerts/            Job alerts management
│   │       ├── referrals/         Referral finder
│   │       ├── tracker/           Kanban + table tracker
│   │       ├── analytics/         Analytics dashboard
│   │       └── settings/          AI tier management
│   ├── components/
│   │   └── layout/
│   │       ├── Sidebar.tsx        Navigation sidebar
│   │       └── Header.tsx         Page header + tier badge
│   └── lib/
│       ├── api.ts             Typed API client + streaming helper
│       ├── auth.ts            Auth.js v5 config
│       ├── store.ts           Zustand global state
│       └── utils.ts           Helper functions
│
├── supabase/
│   └── schema.sql             Complete DB schema + RLS policies
│
└── docker-compose.yml         Run full stack locally
```

---

## Environment Variables Reference

### Backend (required)
| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string from Supabase |
| `SECRET_KEY` | Random 32+ char string for JWT signing |
| `GEMINI_API_KEY` | Your Gemini key — powers all free users |

### Backend (optional but recommended)
| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Your Claude key — powers premium users |
| `GOOGLE_CLIENT_ID/SECRET` | Google OAuth |
| `GITHUB_CLIENT_ID/SECRET` | GitHub OAuth |
| `RESEND_API_KEY` | Email for job alerts |
| `ADZUNA_APP_ID/KEY` | More job results |

### Frontend (required)
| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Backend URL |
| `AUTH_SECRET` | Random 32+ char string |

---

## API Documentation

When running locally, full interactive API docs are at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Roadmap

- [ ] Phase 2: Stripe subscriptions ($9-15/month Pro tier)
- [ ] Phase 2: LinkedIn OAuth login
- [ ] Phase 2: Resume version history
- [ ] Phase 2: Interview scheduler (Google Calendar sync)
- [ ] Phase 3: Mobile app (React Native)
- [ ] Phase 3: Browser extension (score jobs while browsing)
- [ ] Phase 3: Team plans for agencies and bootcamps

---

## License

MIT — free to use, modify, and deploy.
