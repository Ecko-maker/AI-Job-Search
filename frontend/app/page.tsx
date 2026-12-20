// frontend/app/page.tsx — Marketing landing page
import Link from "next/link";
import { EXPERIMENTAL_ENABLED } from "@/lib/features";

// Core features first; experimental ones only appear when the flag is on.
const allFeatures = [
  { icon: "🔍", name: "Job Matching",          desc: "Embedding retrieval + LLM rerank. Every match score comes with the reason behind it", badge: "Core" },
  { icon: "🎯", name: "Checked Tailoring",     desc: "Tailor to a job ad; any line adding a skill, title, number or date you didn't write is blocked", badge: "Core" },
  { icon: "📏", name: "Measured, not promised", desc: "Ranking eval (NDCG@10, P@5 vs keyword baseline) and a fabrication eval targeting 0 invented claims", badge: "Core" },
  { icon: "📄", name: "Résumé Parsing",        desc: "Upload PDF or DOCX and get structured skills and experience",    badge: null },
  { icon: "🎤", name: "Interview Prep",        desc: "Questions, STAR answers, mock interview & thank-you letters",     badge: null },
  { icon: "🏢", name: "Company Research",      desc: "Culture, news, red flags & interview talking points",             badge: null },
  { icon: "🗂️", name: "Application Tracker",  desc: "Kanban board for every job you apply to",                         badge: null },
  { icon: "📊", name: "Analytics Dashboard",   desc: "Response rates, skills gap, and job search performance",          badge: null },
  { icon: "💼", name: "LinkedIn Optimizer",    desc: "Rewrite your profile for recruiter visibility",                   badge: "Experimental", experimental: true },
  { icon: "💰", name: "Salary Negotiation",    desc: "Analyse offers and draft negotiation scripts",                    badge: "Experimental", experimental: true },
  { icon: "📧", name: "Cold Email Generator",  desc: "Personalised outreach emails",                                    badge: "Experimental", experimental: true },
  { icon: "🔔", name: "Job Alerts",            desc: "Daily email with your top-ranked matches",                        badge: "Experimental", experimental: true },
  { icon: "🤝", name: "Referral Finder",       desc: "Referral outreach scripts",                                       badge: "Experimental", experimental: true },
];
const features = allFeatures.filter((f) => EXPERIMENTAL_ENABLED || !f.experimental);

const tiers = [
  {
    name:    "Free",
    icon:    "🆓",
    price:   "$0",
    period:  "forever",
    ai:      "Google Gemini AI",
    color:   "border-green-200 bg-green-50",
    btnColor:"bg-green-600 hover:bg-green-700",
    perks:   ["Matching + checked tailoring", "Gemini AI", "No credit card needed", "No time limit"],
  },
  {
    name:    "Premium",
    icon:    "⭐",
    price:   "$0",
    period:  "for now",
    ai:      "Claude AI",
    color:   "border-amber-200 bg-amber-50",
    btnColor:"bg-amber-600 hover:bg-amber-700",
    perks:   ["Matching + checked tailoring", "Claude AI", "Live web search in research"],
  },
  {
    name:    "Own Key",
    icon:    "🔑",
    price:   "~$0.30",
    period:  "per session",
    ai:      "Claude AI",
    color:   "border-purple-200 bg-purple-50",
    btnColor:"bg-purple-600 hover:bg-purple-700",
    perks:   ["Matching + checked tailoring", "Unlimited usage", "Your Anthropic key", "Pay only what you use"],
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">

      {/* ── NAV ─────────────────────────────────────────────── */}
      <nav className="sticky top-0 z-50 border-b border-slate-100 bg-white/80 backdrop-blur">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold text-xl text-slate-900">
            <span className="text-2xl">🚀</span> Job Search Assistant
          </div>
          <div className="flex items-center gap-3">
            <Link href="/auth/login" className="text-sm text-slate-600 hover:text-slate-900 font-medium px-4 py-2 rounded-lg hover:bg-slate-50 transition-colors">
              Sign in
            </Link>
            <Link href="/auth/signup" className="text-sm bg-brand-600 text-white font-medium px-4 py-2 rounded-lg hover:bg-brand-700 transition-colors">
              Get started free
            </Link>
          </div>
        </div>
      </nav>

      {/* ── HERO ────────────────────────────────────────────── */}
      <section className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-brand-900 to-slate-900 text-white py-24 px-6">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_30%_50%,rgba(99,102,241,0.3),transparent_60%)]" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_70%_50%,rgba(168,85,247,0.2),transparent_60%)]" />
        <div className="relative max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 bg-white/10 border border-white/20 rounded-full px-4 py-1.5 text-sm font-medium text-brand-200 mb-6">
            <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
            Free to use — no credit card required
          </div>
          <h1 className="text-5xl sm:text-6xl font-bold tracking-tight mb-6 leading-tight">
            Your AI-Powered<br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-300 to-purple-300">
              Job Search Companion
            </span>
          </h1>
          <p className="text-xl text-slate-300 mb-10 max-w-2xl mx-auto leading-relaxed">
            Job matching that explains every score, and résumé tailoring that checks its own work:
            every tailored line traces back to your résumé, and invented claims are blocked.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link href="/auth/signup" className="bg-brand-500 hover:bg-brand-400 text-white font-semibold px-8 py-4 rounded-xl text-lg transition-colors shadow-lg shadow-brand-500/25">
              Start for free →
            </Link>
            <Link href="/auth/login" className="bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold px-8 py-4 rounded-xl text-lg transition-colors">
              Sign in
            </Link>
          </div>
          <p className="text-slate-400 text-sm mt-6">
            Powered by Google Gemini (free) or Anthropic Claude (premium) · $0 to start
          </p>
        </div>
      </section>

      {/* ── FEATURES ────────────────────────────────────────── */}
      <section className="py-20 px-6 bg-slate-50">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-14">
            <h2 className="text-3xl font-bold text-slate-900 mb-4">Everything you need to land your next job</h2>
            <p className="text-slate-500 text-lg">Matching and tailoring that check their own work.</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {features.map((f) => (
              <div key={f.name} className="bg-white border border-slate-200 rounded-2xl p-5 hover:shadow-md transition-shadow">
                <div className="text-3xl mb-3">{f.icon}</div>
                <div className="flex items-center gap-2 mb-2">
                  <h3 className="font-semibold text-slate-900">{f.name}</h3>
                  {f.badge && (
                    <span className="text-xs font-bold bg-brand-100 text-brand-700 px-2 py-0.5 rounded-full">
                      {f.badge}
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-500">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── TIERS ───────────────────────────────────────────── */}
      <section className="py-20 px-6 bg-white">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-14">
            <h2 className="text-3xl font-bold text-slate-900 mb-4">Simple pricing — start free, always</h2>
            <p className="text-slate-500 text-lg">No subscriptions yet. Choose how you want to use AI.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {tiers.map((t) => (
              <div key={t.name} className={`border-2 rounded-2xl p-6 ${t.color}`}>
                <div className="text-3xl mb-2">{t.icon}</div>
                <h3 className="text-xl font-bold text-slate-900">{t.name}</h3>
                <div className="flex items-baseline gap-1 my-3">
                  <span className="text-3xl font-bold text-slate-900">{t.price}</span>
                  <span className="text-slate-500 text-sm">/{t.period}</span>
                </div>
                <p className="text-sm font-medium text-slate-600 mb-4">{t.ai}</p>
                <ul className="space-y-2 mb-6">
                  {t.perks.map((p) => (
                    <li key={p} className="flex items-center gap-2 text-sm text-slate-700">
                      <span className="text-green-500">✓</span> {p}
                    </li>
                  ))}
                </ul>
                <Link href="/auth/signup" className={`block text-center text-white font-semibold py-2.5 rounded-xl transition-colors ${t.btnColor}`}>
                  Get started
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── FOOTER ──────────────────────────────────────────── */}
      <footer className="bg-slate-900 text-slate-400 py-12 px-6 text-center text-sm">
        <div className="text-2xl mb-3">🚀</div>
        <p className="font-semibold text-white mb-2">Job Search Assistant</p>
        <p>Built with Next.js · FastAPI · Claude AI · Gemini AI</p>
        <p className="mt-4 text-slate-600">© {new Date().getFullYear()} Job Search Assistant. Free to use.</p>
      </footer>
    </div>
  );
}
