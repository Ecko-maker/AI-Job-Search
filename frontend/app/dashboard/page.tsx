// frontend/app/dashboard/page.tsx
"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import Header from "@/components/layout/Header";
import { useAuthStore } from "@/lib/store";
import { useTrackerStore } from "@/lib/store";
import { authApi, trackerApi } from "@/lib/api";
import { cn, statusColor, formatDate, tierLabel } from "@/lib/utils";
import { toast } from "sonner";
import { EXPERIMENTAL_ENABLED } from "@/lib/features";

const allQuickActions: { href: string; icon: string; label: string; desc: string; experimental?: boolean }[] = [
  { href: "/dashboard/resume",     icon: "📄", label: "Upload Résumé",       desc: "Parse, rewrite & tailor"   },
  { href: "/dashboard/jobs",       icon: "🔍", label: "Search Jobs",          desc: "Ranked matches + reasons"  },
  { href: "/dashboard/interview",  icon: "🎯", label: "Interview Prep",       desc: "Questions & STAR answers"  },
  { href: "/dashboard/research",   icon: "🏢", label: "Research Company",     desc: "Culture, news & red flags" },
  { href: "/dashboard/linkedin",   icon: "💼", label: "LinkedIn Optimizer",   desc: "Boost recruiter visibility", experimental: true },
  { href: "/dashboard/salary",     icon: "💰", label: "Salary Negotiation",   desc: "Analyse your offer"        , experimental: true },
  { href: "/dashboard/cold-email", icon: "📧", label: "Cold Email",           desc: "Outreach generator"        , experimental: true },
  { href: "/dashboard/alerts",     icon: "🔔", label: "Job Alerts",           desc: "Daily email matches"       , experimental: true },
  { href: "/dashboard/referrals",  icon: "🤝", label: "Referral Finder",      desc: "Get warm introductions"    , experimental: true },
  { href: "/dashboard/tracker",    icon: "🗂️", label: "Application Tracker",  desc: "Kanban board"              },
  { href: "/dashboard/analytics",  icon: "📊", label: "Analytics",            desc: "Response rates & gaps"     },
  { href: "/dashboard/settings",   icon: "⚙️", label: "Settings & AI Tier",   desc: "Upgrade for Claude AI"     },
];
const quickActions = allQuickActions.filter((a) => EXPERIMENTAL_ENABLED || !a.experimental);

const statusEmoji: Record<string, string> = {
  saved: "📌", applied: "📤", interview: "🎯",
  offer: "🎉", rejected: "❌", withdrawn: "🚫",
};

export default function DashboardPage() {
  const user         = useAuthStore((s) => s.user);
  const setUser      = useAuthStore((s) => s.setUser);
  const applications = useTrackerStore((s) => s.applications);
  const setApps      = useTrackerStore((s) => s.setApplications);
  const [loading, setLoading] = useState(true);
  const tier = tierLabel(user?.tier ?? "free");

  useEffect(() => {
    async function load() {
      try {
        const [userRes, appsRes] = await Promise.all([
          authApi.me(),
          trackerApi.list(),
        ]);
        setUser(userRes.data);
        setApps(appsRes.data);
      } catch {
        toast.error("Failed to load dashboard data.");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const stats = {
    total:      applications.length,
    applied:    applications.filter((a) => ["applied","interview","offer","rejected"].includes(a.status)).length,
    interviews: applications.filter((a) => a.status === "interview").length,
    offers:     applications.filter((a) => a.status === "offer").length,
  };

  const responseRate = stats.applied > 0
    ? Math.round((stats.interviews / stats.applied) * 100)
    : 0;

  const recentApps = [...applications]
    .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
    .slice(0, 5);

  return (
    <div>
      <Header
        title={`Welcome back${user?.name ? `, ${user.name.split(" ")[0]}` : ""}! 👋`}
        subtitle="Here's your job search overview"
      />

      <div className="p-6 space-y-8 max-w-7xl">

        {/* ── Tier banner ──────────────────────────────────── */}
        {user?.tier === "free" && (
          <div className="bg-gradient-to-r from-brand-600 to-purple-600 rounded-2xl p-5 text-white flex items-center justify-between flex-wrap gap-4">
            <div>
              <p className="font-bold text-lg">🆓 You&apos;re on the Free tier — Gemini AI</p>
              <p className="text-brand-100 text-sm mt-0.5">
                Upgrade to Premium for Claude AI — better results and live web search.
              </p>
            </div>
            <Link href="/dashboard/settings"
              className="bg-white text-brand-700 font-semibold px-5 py-2.5 rounded-xl text-sm hover:bg-brand-50 transition-colors whitespace-nowrap">
              Upgrade to Premium →
            </Link>
          </div>
        )}
        {user?.tier === "premium" && (
          <div className="bg-gradient-to-r from-amber-500 to-orange-500 rounded-2xl p-5 text-white flex items-center gap-4">
            <span className="text-3xl">⭐</span>
            <div>
              <p className="font-bold">Premium — Claude AI Active</p>
              <p className="text-amber-100 text-sm">You have access to Claude for all features.</p>
            </div>
          </div>
        )}
        {user?.tier === "own_key" && (
          <div className="bg-gradient-to-r from-purple-600 to-indigo-600 rounded-2xl p-5 text-white flex items-center gap-4">
            <span className="text-3xl">🔑</span>
            <div>
              <p className="font-bold">Own Key — Claude AI · Unlimited Access</p>
              <p className="text-purple-100 text-sm">Using your Anthropic key. No daily limits.</p>
            </div>
          </div>
        )}

        {/* ── Stats ────────────────────────────────────────── */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: "Applications",    value: stats.total,      color: "text-slate-900",   icon: "📋" },
            { label: "Applied",         value: stats.applied,    color: "text-blue-600",    icon: "📤" },
            { label: "Interviews",      value: stats.interviews, color: "text-purple-600",  icon: "🎯" },
            { label: "Response Rate",   value: `${responseRate}%`, color: responseRate >= 20 ? "text-green-600" : "text-slate-700", icon: "📈" },
          ].map((s) => (
            <div key={s.label} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <div className="text-2xl mb-2">{s.icon}</div>
              <div className={cn("text-3xl font-bold", s.color)}>{loading ? "—" : s.value}</div>
              <div className="text-sm text-slate-500 mt-1">{s.label}</div>
            </div>
          ))}
        </div>

        {/* ── Quick Actions ─────────────────────────────────── */}
        <div>
          <h2 className="text-lg font-bold text-slate-900 mb-4">All Features</h2>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {quickActions.map((action) => (
              <Link key={action.href} href={action.href}
                className="bg-white border border-slate-200 rounded-xl p-4 hover:shadow-md hover:border-brand-200 transition-all group">
                <div className="text-2xl mb-2 group-hover:scale-110 transition-transform">{action.icon}</div>
                <div className="font-semibold text-slate-900 text-sm">{action.label}</div>
                <div className="text-xs text-slate-400 mt-0.5">{action.desc}</div>
              </Link>
            ))}
          </div>
        </div>

        {/* ── Recent Applications ───────────────────────────── */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-slate-900">Recent Applications</h2>
            <Link href="/dashboard/tracker" className="text-sm text-brand-600 hover:underline font-medium">
              View all →
            </Link>
          </div>
          {loading ? (
            <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-slate-400">
              Loading…
            </div>
          ) : recentApps.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
              <div className="text-4xl mb-3">🔍</div>
              <p className="font-semibold text-slate-700">No applications yet</p>
              <p className="text-sm text-slate-400 mt-1">Search for jobs to get started</p>
              <Link href="/dashboard/jobs"
                className="inline-block mt-4 bg-brand-600 text-white text-sm font-medium px-5 py-2.5 rounded-xl hover:bg-brand-700 transition-colors">
                Search Jobs →
              </Link>
            </div>
          ) : (
            <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
              {recentApps.map((app, i) => (
                <div key={app.id}
                  className={cn("flex items-center gap-4 px-5 py-4", i < recentApps.length - 1 && "border-b border-slate-100")}>
                  <div className="text-xl">{statusEmoji[app.status] ?? "📌"}</div>
                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-slate-900 text-sm truncate">{app.job?.title ?? "—"}</p>
                    <p className="text-xs text-slate-400 truncate">{app.job?.company ?? "—"}</p>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    {app.job?.match_score != null && (
                      <span className="text-xs font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-full" title={app.job.match_details?.reason}>
                        {Math.round(app.job.match_score)}
                      </span>
                    )}
                    <span className={cn("text-xs font-medium px-2.5 py-1 rounded-full", statusColor(app.status))}>
                      {app.status.charAt(0).toUpperCase() + app.status.slice(1)}
                    </span>
                    <span className="text-xs text-slate-400 hidden sm:block">
                      {formatDate(app.updated_at)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* ── Quota info (free/premium) ─────────────────────── */}
        {user?.quota && user.tier !== "own_key" && (
          <div>
            <h2 className="text-lg font-bold text-slate-900 mb-4">Daily Usage</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
              {Object.entries(user.quota.quotas).map(([cat, q]) => (
                <div key={cat} className="bg-white border border-slate-200 rounded-xl p-4">
                  <div className="text-xs text-slate-400 mb-1 capitalize">{cat.replace("_", " ")}</div>
                  <div className="flex items-baseline gap-1">
                    <span className="text-xl font-bold text-slate-900">{q.used}</span>
                    <span className="text-xs text-slate-400">/ {q.limit}</span>
                  </div>
                  <div className="mt-2 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className={cn("h-full rounded-full transition-all", q.remaining === 0 ? "bg-red-400" : "bg-brand-500")}
                      style={{ width: `${Math.min(100, (q.used / q.limit) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <p className="text-xs text-slate-400 mt-2">Resets at midnight UTC · {user.quota.resets_at}</p>
          </div>
        )}
      </div>
    </div>
  );
}
