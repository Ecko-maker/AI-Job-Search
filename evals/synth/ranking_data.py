# evals/synth/ranking_data.py
# ─────────────────────────────────────────────────────────────
# Builds the labeled ranking set: synthetic résumés × synthetic jobs
# with graded relevance (0-3). Everything is fictional and generated
# from a fixed seed — no real people, employers or postings.
#
# Labels come from LATENT attributes (role family + seniority), never
# from text overlap:
#   same family, same seniority        → 3
#   same family, seniority ±1          → 2
#   same family, seniority ±2 or more  → 1
#   adjacent family, seniority ±1      → 1
#   anything else (incl. distractors)  → 0
# Relevant for precision@5 = label ≥ 2.
#
# To keep the keyword baseline honest-but-not-handed-the-answer:
#   - résumés describe work in achievement language, jobs in
#     responsibility language (different vocab for the same work);
#   - each job lists only a sample of its family's skills;
#   - "distractor" jobs (recruiting, teaching, sales engineering…) are
#     stuffed with tech keywords but are a different job entirely.
#
# Run:  python -m evals.synth.ranking_data   (writes evals/data/ranking.json)
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import random
from pathlib import Path

SEED = 20261220
OUT = Path(__file__).resolve().parents[1] / "data" / "ranking.json"

LEVELS = ["Junior", "Mid-level", "Senior", "Lead"]
YEARS = {0: (0, 2), 1: (2, 5), 2: (5, 9), 3: (8, 14)}
POSTINGS_PER_LEVEL = 2  # so each résumé has ~5 relevant jobs and P@5 can discriminate

# family: role noun, skills, résumé achievements (past tense), job duties (job-ad voice)
FAMILIES: dict[str, dict] = {
    "backend": dict(
        role="Backend Engineer",
        skills=["Python", "Go", "PostgreSQL", "REST APIs", "Docker", "Redis", "gRPC", "Kafka"],
        did=["shipped services that process customer orders", "split a monolith into smaller services",
             "tuned slow database queries", "wrote integration tests for payment flows",
             "kept on-call uptime above target"],
        duties=["Own server-side systems that power our product", "Design data models and service interfaces",
                "Improve reliability and throughput of production services", "Participate in on-call rotation"]),
    "frontend": dict(
        role="Frontend Engineer",
        skills=["TypeScript", "React", "Next.js", "CSS", "Accessibility", "Jest", "GraphQL"],
        did=["rebuilt the checkout page in a component library", "cut page load time on mobile browsers",
             "added keyboard navigation across the app", "set up visual regression tests"],
        duties=["Craft responsive, accessible user interfaces", "Partner with designers on interaction details",
                "Own client-side performance", "Maintain our shared component system"]),
    "mobile": dict(
        role="Mobile Developer",
        skills=["Swift", "Kotlin", "iOS", "Android", "React Native", "Firebase"],
        did=["released the iOS app to the App Store", "added offline mode to the Android app",
             "reduced app crash rate", "built push notification flows"],
        duties=["Build native experiences for phones and tablets", "Ship releases through app store review",
                "Profile and fix memory and battery issues"]),
    "data_eng": dict(
        role="Data Engineer",
        skills=["Python", "SQL", "Airflow", "Spark", "Snowflake", "dbt", "Kafka"],
        did=["moved nightly batch jobs to an orchestrated scheduler", "built a warehouse layer analysts query daily",
             "added data quality checks to ingestion", "streamed clickstream events into the lake"],
        duties=["Design and operate data pipelines", "Model warehouse tables for analytics consumers",
                "Ensure data freshness and correctness SLAs"]),
    "analyst": dict(
        role="Data Analyst",
        skills=["SQL", "Tableau", "Excel", "Python", "Looker", "A/B Testing", "Statistics"],
        did=["built weekly dashboards leadership reviews", "analysed churn drivers for the subscription team",
             "designed experiment readouts for product changes", "automated monthly reporting"],
        duties=["Turn business questions into analyses", "Own dashboards and metric definitions",
                "Present findings to stakeholders"]),
    "ml": dict(
        role="Machine Learning Engineer",
        skills=["Python", "PyTorch", "scikit-learn", "MLOps", "NLP", "Kubernetes", "AWS"],
        did=["trained a ranking model for search results", "deployed models behind a low-latency endpoint",
             "built feature pipelines for model training", "set up model monitoring for drift"],
        duties=["Train, evaluate and deploy models to production", "Own the ML platform and feature store",
                "Collaborate with research on new modelling approaches"]),
    "devops": dict(
        role="DevOps Engineer",
        skills=["AWS", "Kubernetes", "Terraform", "CI/CD", "Docker", "Prometheus", "Linux"],
        did=["moved deployments to infrastructure as code", "cut cloud spend by rightsizing instances",
             "built the deployment pipeline teams use daily", "set up alerting dashboards"],
        duties=["Run cloud infrastructure and deployment tooling", "Improve developer velocity and release safety",
                "Own observability and incident response"]),
    "security": dict(
        role="Security Engineer",
        skills=["Threat Modeling", "AWS", "SIEM", "Penetration Testing", "Python", "SOC 2"],
        did=["ran threat models for new features", "triaged vulnerability reports", "hardened cloud IAM policies",
             "prepared evidence for a compliance audit"],
        duties=["Secure our cloud and application stack", "Lead incident investigations",
                "Drive compliance programs"]),
    "qa": dict(
        role="QA Engineer",
        skills=["Selenium", "Cypress", "Test Automation", "Python", "JIRA", "API testing"],
        did=["automated the regression suite", "built a test data generator", "caught release-blocking bugs before launch",
             "added API contract tests"],
        duties=["Own test strategy for releases", "Build and maintain automated tests", "Partner with developers on quality"]),
    "pm": dict(
        role="Product Manager",
        skills=["Roadmapping", "Product Strategy", "User Research", "SQL", "Stakeholder Management", "Agile"],
        did=["launched a self-serve onboarding flow", "set quarterly priorities with engineering leads",
             "ran customer interviews to shape the roadmap", "defined success metrics for a new feature"],
        duties=["Own the roadmap for a product area", "Define requirements and success metrics",
                "Align engineering, design and go-to-market teams"]),
    "design": dict(
        role="Product Designer",
        skills=["Figma", "Prototyping", "User Research", "Design Systems", "Wireframing"],
        did=["redesigned the onboarding experience", "built a shared design system", "ran usability sessions",
             "prototyped a new navigation model"],
        duties=["Design end-to-end product experiences", "Run research and usability testing", "Contribute to our design system"]),
    "marketing": dict(
        role="Growth Marketer",
        skills=["SEO", "Google Analytics", "Email Marketing", "A/B Testing", "Content Strategy", "HubSpot"],
        did=["grew organic traffic through content", "ran lifecycle email campaigns", "tested landing page variants",
             "built attribution reporting"],
        duties=["Own acquisition channels and experiments", "Plan and run campaigns", "Report on funnel performance"]),
}

ADJACENT = {frozenset(p) for p in [
    ("backend", "devops"), ("backend", "data_eng"), ("backend", "qa"), ("frontend", "mobile"),
    ("frontend", "design"), ("frontend", "qa"), ("data_eng", "analyst"), ("data_eng", "ml"), ("ml", "analyst"),
    ("devops", "security"), ("pm", "design"), ("pm", "marketing"), ("analyst", "marketing"),
]}

# Distractors: keyword-stuffed jobs that aren't the candidate's kind of work.
DISTRACTORS = [
    ("Technical Recruiter", "Recruit engineers skilled in Python, Go, React, TypeScript, AWS, Kubernetes, SQL and Spark. "
     "Screen candidates on PostgreSQL, Docker, Terraform and machine learning experience.",
     ["Python", "React", "AWS", "Kubernetes", "SQL"]),
    ("Coding Bootcamp Instructor", "Teach adult learners Python, SQL, React, JavaScript and data analysis with Tableau and Excel. "
     "Grade projects on REST APIs and dashboards.", ["Python", "SQL", "React", "Tableau", "Excel"]),
    ("Sales Engineer", "Demo our cloud platform to buyers: AWS, Kubernetes, Terraform, CI/CD and Docker integrations. "
     "Answer RFPs on security and SOC 2.", ["AWS", "Kubernetes", "Terraform", "Docker", "SOC 2"]),
    ("Technical Writer", "Document APIs, SDKs and data pipelines. Familiar with Python, REST APIs, GraphQL, Airflow and Snowflake.",
     ["Python", "REST APIs", "GraphQL", "Airflow"]),
    ("IT Support Specialist", "Support employees' laptops and accounts; scripting in Python and Bash, Linux, AWS console access.",
     ["Python", "Linux", "AWS"]),
    ("Developer Advocate", "Speak at meetups about React, Next.js, TypeScript, PyTorch and machine learning; write sample apps.",
     ["React", "TypeScript", "PyTorch", "Next.js"]),
]

FIRST = ["Arlo", "Brin", "Caela", "Dovan", "Elsin", "Fenna", "Garrow", "Halia", "Ivor", "Jessa", "Kael", "Lirien",
         "Maro", "Nyla", "Orrin", "Pella", "Quill", "Renn", "Sora", "Tamsin", "Ulric", "Vesna", "Wren", "Yorick"]
LAST = ["Ashgrove", "Brackwater", "Coldmere", "Dunlow", "Emberly", "Fairholt", "Greywick", "Hollins", "Ironvale",
        "Juniper", "Kestrel", "Larkspur"]
COMPANIES = ["Quillfeather Labs", "Brambleworks", "Tidewell Systems", "Orchard Loop", "Cinderpeak", "Harborlight",
             "Mossbank Digital", "Lanternfish", "Copperleaf", "Saltmarsh Analytics", "Glimmerhaus", "Stonecrop"]


def label(r_family: str, r_level: int, j_family: str | None, j_level: int | None) -> int:
    if j_family is None:  # distractor
        return 0
    diff = abs(r_level - j_level)
    if r_family == j_family:
        return 3 if diff == 0 else 2 if diff == 1 else 1
    if frozenset((r_family, j_family)) in ADJACENT and diff <= 1:
        return 1
    return 0


def make_jobs(rng: random.Random) -> list[dict]:
    jobs = []
    for fam, f in FAMILIES.items():
        for lvl, level in enumerate(LEVELS):
            for post in range(POSTINGS_PER_LEVEL):
                lo, hi = YEARS[lvl]
                req = rng.sample(f["skills"], k=min(4, len(f["skills"])))
                duties = rng.sample(f["duties"], k=min(3, len(f["duties"])))
                title = f["role"] if level == "Mid-level" else f"{level} {f['role']}"
                desc = (f"{rng.choice(COMPANIES)} is hiring a {title}. " + " ".join(d + "." for d in duties) +
                        f" You bring {lo}-{hi} years of experience with " + ", ".join(req[:-1]) + f" and {req[-1]}.")
                jobs.append(dict(id=f"job-{fam}-{lvl}-{post}", title=title, company=rng.choice(COMPANIES), description=desc,
                                 required_skills=req, family=fam, level=lvl))
    for n, (title, desc, req) in enumerate(DISTRACTORS):
        jobs.append(dict(id=f"job-distractor-{n}", title=title, company=rng.choice(COMPANIES), description=desc,
                         required_skills=req, family=None, level=None))
    return jobs


def make_resumes(rng: random.Random, per_family: int = 2) -> list[dict]:
    resumes, names = [], iter(rng.sample([f"{a} {b}" for a in FIRST for b in LAST], k=len(FAMILIES) * per_family))
    for fam, f in FAMILIES.items():
        for lvl in rng.sample(range(len(LEVELS)), k=per_family):
            name, years = next(names), rng.randint(*YEARS[lvl])
            skills = rng.sample(f["skills"], k=min(5, len(f["skills"])))
            title = f["role"] if lvl == 1 else f"{LEVELS[lvl]} {f['role']}"
            bullets = [b[0].upper() + b[1:] for b in rng.sample(f["did"], k=min(3, len(f["did"])))]
            text = "\n".join([
                name, f"{title} · {years} years of experience",
                f"{title}, {rng.choice(COMPANIES)}",
                *[f"- {b}" for b in bullets],
                "Skills: " + ", ".join(skills),
            ])
            resumes.append(dict(id=f"res-{fam}-{lvl}", raw_text=text, skills=skills, target_role=title,
                                experience=[{"title": title}], family=fam, level=lvl))
    return resumes


def build() -> dict:
    rng = random.Random(SEED)
    jobs, resumes = make_jobs(rng), make_resumes(rng)
    labels = {r["id"]: {j["id"]: label(r["family"], r["level"], j["family"], j["level"]) for j in jobs} for r in resumes}
    return {"seed": SEED, "note": "Synthetic, fictional data; labels from latent family/seniority attributes.",
            "resumes": resumes, "jobs": jobs, "labels": labels}


if __name__ == "__main__":
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    rel = sum(1 for r in data["labels"].values() for v in r.values() if v >= 2)
    print(f"wrote {OUT} — {len(data['resumes'])} résumés × {len(data['jobs'])} jobs, {rel} relevant pairs (label ≥2)")
