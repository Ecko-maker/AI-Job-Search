// frontend/app/dashboard/jobs/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { jobsApi } from "@/lib/api";
import { useJobsStore, useTrackerStore } from "@/lib/store";
import { cn, formatSalary, timeAgo } from "@/lib/utils";
import { toast } from "sonner";

export default function JobsPage() {
  const [keywords, setKeywords]   = useState("");
  const [location, setLocation]   = useState("");
  const [loading, setLoading]     = useState(false);
  const [manualUrl, setManualUrl] = useState("");
  const [manualResult, setManualResult] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"search"|"manual"|"saved">("search");
  const { searchResults, searchMeta, isSearching, setResults, setSearching } = useJobsStore();
  const applications = useTrackerStore((s) => s.applications);
  const [expanded, setExpanded]   = useState<Set<string>>(new Set());

  async function handleSearch() {
    if (!keywords.trim()) return;
    setSearching(true);
    try {
      const res = await jobsApi.search(keywords, location);
      setResults(res.data.jobs, { total: res.data.total_fetched, qualifying: res.data.qualifying });
      toast.success(`Found ${res.data.qualifying} matching jobs!`);
    } catch (e: any) {
      toast.error(e.response?.data?.detail || "Search failed.");
      setSearching(false);
    }
  }

  async function handleSave(jobId: string) {
    try {
      await jobsApi.saveToTracker(jobId);
      toast.success("Saved to tracker!");
    } catch (e: any) {
      toast.error(e.response?.data?.detail || "Save failed.");
    }
  }

  async function handleManualScore() {
    if (!manualUrl.trim()) return;
    setLoading(true);
    try {
      const res = await jobsApi.scoreManual(manualUrl);
      setManualResult(res.data);
    } catch (e: any) {
      toast.error(e.response?.data?.detail || "Scoring failed.");
    } finally { setLoading(false); }
  }

  function toggleExpand(id: string) {
    setExpanded(prev => { const n = new Set(prev); n.has(id) ? n.delete(id) : n.add(id); return n; });
  }

  const tabs = [
    { id: "search", label: "🔎 Search Jobs" },
    { id: "manual", label: "🔗 Paste URL"   },
    { id: "saved",  label: "💾 Saved Jobs"  },
  ] as const;

  return (
    <div>
      <Header title="🔍 Job Hunter" subtitle="Only shows jobs where your ATS score is 90 or above" />
      <div className="p-6 max-w-5xl space-y-6">

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-100 p-1 rounded-xl w-fit">
          {tabs.map(t => (
            <button key={t.id} onClick={() => setActiveTab(t.id)}
              className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-colors",
                activeTab === t.id ? "bg-white shadow text-slate-900" : "text-slate-500 hover:text-slate-700")}>
              {t.label}
            </button>
          ))}
        </div>

        {/* SEARCH */}
        {activeTab === "search" && (
          <div className="space-y-5">
            <div className="bg-white border border-slate-200 rounded-2xl p-5">
              <div className="flex gap-3 flex-wrap">
                <input value={keywords} onChange={e => setKeywords(e.target.value)}
                  onKeyDown={e => e.key === "Enter" && handleSearch()}
                  placeholder="Senior Engineer, Python, AWS…"
                  className="flex-1 min-w-48 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
                <input value={location} onChange={e => setLocation(e.target.value)}
                  placeholder="New York (optional)"
                  className="w-44 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
                <button onClick={handleSearch} disabled={!keywords.trim() || isSearching}
                  className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors whitespace-nowrap">
                  {isSearching ? "Searching…" : "🚀 Search & Score"}
                </button>
              </div>
              <p className="text-xs text-slate-400 mt-3">Sources: RemoteOK · We Work Remotely · Adzuna · The Muse · Add keys in sidebar for more</p>
            </div>

            {searchMeta && (
              <div className="grid grid-cols-3 gap-4">
                {[
                  { label: "Jobs Fetched",  value: searchMeta.total,      color: "text-slate-900" },
                  { label: "ATS ≥ 90",      value: searchMeta.qualifying, color: "text-green-600" },
                  { label: "Match Rate",    value: `${Math.round(searchMeta.qualifying / Math.max(searchMeta.total,1) * 100)}%`, color: "text-brand-600" },
                ].map(s => (
                  <div key={s.label} className="bg-white border border-slate-200 rounded-xl p-4 text-center">
                    <div className={cn("text-3xl font-bold", s.color)}>{s.value}</div>
                    <div className="text-xs text-slate-400 mt-1">{s.label}</div>
                  </div>
                ))}
              </div>
            )}

            {isSearching && (
              <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
                <div className="text-4xl mb-3 animate-bounce">🔍</div>
                <p className="font-semibold text-slate-700">Fetching and scoring jobs…</p>
                <p className="text-sm text-slate-400 mt-1">This takes 1–2 minutes. Each job is scored against your résumé.</p>
              </div>
            )}

            {!isSearching && searchResults.length === 0 && searchMeta && (
              <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
                <div className="text-4xl mb-3">😕</div>
                <p className="font-semibold text-slate-700">No jobs scored 90 or above</p>
                <p className="text-sm text-slate-400 mt-1">Try broader keywords, or update your résumé with more relevant skills.</p>
              </div>
            )}

            {searchResults.map((job: any) => (
              <div key={job.id || job.apply_url} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm hover:shadow-md transition-shadow">
                <div className="flex items-start justify-between gap-4 flex-wrap">
                  <div className="flex-1 min-w-0">
                    <h3 className="font-bold text-slate-900 text-lg">{job.title}</h3>
                    <p className="text-slate-500 text-sm mt-0.5">🏢 {job.company} &nbsp;·&nbsp; 📍 {job.location || "Remote"} &nbsp;·&nbsp; 💰 {formatSalary(job.salary_min, job.salary_max)}</p>
                    <div className="flex gap-2 mt-2 flex-wrap">
                      <span className="text-xs bg-slate-100 text-slate-600 px-2.5 py-1 rounded-full font-medium">{job.source}</span>
                      {job.is_remote && <span className="text-xs bg-blue-50 text-blue-700 px-2.5 py-1 rounded-full font-medium">🌐 Remote</span>}
                      {job.posted_at && <span className="text-xs text-slate-400">{timeAgo(job.posted_at)}</span>}
                    </div>
                  </div>
                  <div className="text-center shrink-0">
                    <div className={cn("text-2xl font-bold px-3 py-1.5 rounded-xl", (job.ats_score||0) >= 95 ? "bg-green-100 text-green-700" : "bg-emerald-50 text-emerald-700")}>
                      {Math.round(job.ats_score || 0)}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">ATS Match</div>
                  </div>
                </div>
                <div className="flex gap-2 mt-4 flex-wrap">
                  <button onClick={() => toggleExpand(job.id || job.apply_url)} className="text-xs border border-slate-200 text-slate-600 px-3 py-1.5 rounded-lg hover:bg-slate-50 transition-colors">
                    {expanded.has(job.id || job.apply_url) ? "▲ Hide Details" : "▼ Score Details"}
                  </button>
                  <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="text-xs bg-brand-600 text-white px-3 py-1.5 rounded-lg hover:bg-brand-700 transition-colors font-medium">
                    🔗 Apply Now
                  </a>
                  <button onClick={() => handleSave(job.id)} className="text-xs border border-brand-200 text-brand-600 px-3 py-1.5 rounded-lg hover:bg-brand-50 transition-colors">
                    💾 Save
                  </button>
                </div>
                {expanded.has(job.id || job.apply_url) && (
                  <div className="mt-4 pt-4 border-t border-slate-100 space-y-3">
                    {Object.entries(job.ats_breakdown?.breakdown || {}).map(([k, v]: any) => {
                      const pct = Math.round((v.score / v.max) * 100);
                      return (
                        <div key={k}>
                          <div className="flex justify-between text-xs mb-1">
                            <span className="text-slate-600">{k.replace(/_/g," ").replace(/\b\w/g,(c:string)=>c.toUpperCase())}</span>
                            <span className="font-medium">{v.score}/{v.max}</span>
                          </div>
                          <div className="h-1.5 bg-slate-100 rounded-full">
                            <div className={cn("h-full rounded-full", pct>=80?"bg-green-500":pct>=50?"bg-yellow-400":"bg-red-400")} style={{width:`${pct}%`}} />
                          </div>
                          {v.notes && <p className="text-xs text-slate-400 mt-0.5">{v.notes}</p>}
                        </div>
                      );
                    })}
                    {job.ats_breakdown?.summary && <p className="text-sm text-slate-600 bg-slate-50 rounded-lg p-3">{job.ats_breakdown.summary}</p>}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* MANUAL URL */}
        {activeTab === "manual" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">🔗 Score Any Job URL</h3><p className="text-sm text-slate-500 mt-1">Paste a LinkedIn, Greenhouse, or Lever URL and get an instant ATS score.</p></div>
            <div className="flex gap-3">
              <input value={manualUrl} onChange={e => setManualUrl(e.target.value)} placeholder="https://jobs.lever.co/company/job-id"
                className="flex-1 border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
              <button onClick={handleManualScore} disabled={!manualUrl.trim() || loading}
                className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors whitespace-nowrap">
                {loading ? "Scoring…" : "📊 Score"}
              </button>
            </div>
            {manualResult && (
              <div className="space-y-4">
                <div className="text-center py-4">
                  <div className={cn("inline-flex items-center justify-center w-24 h-24 rounded-full text-3xl font-bold border-4", (manualResult.ats_score||0)>=90?"border-green-500 text-green-600 bg-green-50":"border-amber-400 text-amber-600 bg-amber-50")}>
                    {Math.round(manualResult.ats_score||0)}
                  </div>
                  <p className="font-bold mt-2">{(manualResult.ats_score||0)>=90?"✅ Qualifies!":"❌ Below 90"}</p>
                </div>
                <div className="flex gap-3 justify-center">
                  <a href={manualUrl} target="_blank" rel="noopener noreferrer" className="bg-brand-600 text-white text-sm font-medium px-5 py-2.5 rounded-xl hover:bg-brand-700 transition-colors">🔗 Apply Now</a>
                  {(manualResult.ats_score||0)>=90 && <button onClick={() => handleSave(manualResult.id)} className="border border-brand-200 text-brand-600 text-sm font-medium px-5 py-2.5 rounded-xl hover:bg-brand-50 transition-colors">💾 Save</button>}
                </div>
              </div>
            )}
          </div>
        )}

        {/* SAVED JOBS */}
        {activeTab === "saved" && (
          <div className="space-y-3">
            {applications.length === 0 ? (
              <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
                <div className="text-4xl mb-3">💾</div>
                <p className="font-semibold text-slate-700">No saved jobs yet</p>
                <p className="text-sm text-slate-400 mt-1">Search for jobs and save the ones you want to apply to.</p>
              </div>
            ) : applications.map(app => (
              <div key={app.id} className="bg-white border border-slate-200 rounded-xl p-4 flex items-center justify-between gap-4 flex-wrap">
                <div>
                  <p className="font-semibold text-slate-900">{app.job?.title}</p>
                  <p className="text-sm text-slate-400">{app.job?.company} · {app.status}</p>
                </div>
                <div className="flex items-center gap-3">
                  {app.job?.ats_score && <span className="text-sm font-bold text-green-700 bg-green-50 px-2.5 py-1 rounded-full">{Math.round(app.job.ats_score)}</span>}
                  <a href={app.job?.apply_url} target="_blank" rel="noopener noreferrer" className="text-xs bg-brand-600 text-white px-3 py-1.5 rounded-lg hover:bg-brand-700 transition-colors font-medium">Apply →</a>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
