// frontend/app/dashboard/jobs/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { jobsApi, type MatchDetails } from "@/lib/api";
import { useJobsStore, useTrackerStore } from "@/lib/store";
import { cn, formatSalary, matchScoreBg, matchScoreColor, timeAgo } from "@/lib/utils";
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
      setResults(res.data.jobs, { total: res.data.total_fetched, scored: res.data.scored });
      toast.success(`Scored the top ${res.data.scored} of ${res.data.total_fetched} jobs`);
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
      <Header title="🔍 Job Hunter" subtitle="Ranked by match score: embedding similarity, then an LLM rerank with a reason for every score" />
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
                  { label: "Jobs Fetched",   value: searchMeta.total,  color: "text-slate-900" },
                  { label: "Scored by LLM",  value: searchMeta.scored, color: "text-brand-600" },
                  { label: "Strong (85+)",   value: searchResults.filter((j: any) => (j.match_score ?? 0) >= 85).length, color: "text-green-600" },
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
                <p className="text-sm text-slate-400 mt-1">Ranking by embedding similarity, then the top matches get an LLM score and reason.</p>
              </div>
            )}

            {!isSearching && searchResults.length === 0 && searchMeta && (
              <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
                <div className="text-4xl mb-3">😕</div>
                <p className="font-semibold text-slate-700">No jobs could be scored</p>
                <p className="text-sm text-slate-400 mt-1">Try broader keywords.</p>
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
                    <div className={cn("text-2xl font-bold px-3 py-1.5 rounded-xl border", matchScoreBg(job.match_score ?? 0), matchScoreColor(job.match_score ?? 0))}>
                      {job.match_score ?? "–"}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">Match</div>
                  </div>
                </div>
                {job.match_details?.reason && <p className="text-sm text-slate-600 mt-3"><span className="font-medium text-slate-700">Why: </span>{job.match_details.reason}</p>}
                <div className="flex gap-2 mt-4 flex-wrap">
                  <button onClick={() => toggleExpand(job.id || job.apply_url)} className="text-xs border border-slate-200 text-slate-600 px-3 py-1.5 rounded-lg hover:bg-slate-50 transition-colors">
                    {expanded.has(job.id || job.apply_url) ? "▲ Hide Details" : "▼ Match Details"}
                  </button>
                  <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="text-xs bg-brand-600 text-white px-3 py-1.5 rounded-lg hover:bg-brand-700 transition-colors font-medium">
                    🔗 Apply Now
                  </a>
                  <button onClick={() => handleSave(job.id)} className="text-xs border border-brand-200 text-brand-600 px-3 py-1.5 rounded-lg hover:bg-brand-50 transition-colors">
                    💾 Save
                  </button>
                </div>
                {expanded.has(job.id || job.apply_url) && (
                  <MatchDetailsPanel d={job.match_details} />
                )}
              </div>
            ))}
          </div>
        )}

        {/* MANUAL URL */}
        {activeTab === "manual" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">🔗 Score Any Job URL</h3><p className="text-sm text-slate-500 mt-1">Paste a LinkedIn, Greenhouse, or Lever URL and get a match score with the reason behind it.</p></div>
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
                  <div className={cn("inline-flex items-center justify-center w-24 h-24 rounded-full text-3xl font-bold border-4", matchScoreBg(manualResult.match_score ?? 0), matchScoreColor(manualResult.match_score ?? 0))}>
                    {manualResult.match_score ?? "–"}
                  </div>
                  <p className="text-sm text-slate-600 mt-3 max-w-xl mx-auto">{manualResult.match_details?.reason}</p>
                </div>
                <MatchDetailsPanel d={manualResult.match_details} />
                <div className="flex gap-3 justify-center">
                  <a href={manualUrl} target="_blank" rel="noopener noreferrer" className="bg-brand-600 text-white text-sm font-medium px-5 py-2.5 rounded-xl hover:bg-brand-700 transition-colors">🔗 Apply Now</a>
                  {manualResult.id && <button onClick={() => handleSave(manualResult.id)} className="border border-brand-200 text-brand-600 text-sm font-medium px-5 py-2.5 rounded-xl hover:bg-brand-50 transition-colors">💾 Save</button>}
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
                  {app.job?.match_score != null && <span className="text-sm font-bold text-green-700 bg-green-50 px-2.5 py-1 rounded-full" title={app.job.match_details?.reason}>{Math.round(app.job.match_score)}</span>}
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


function MatchDetailsPanel({ d }: { d: MatchDetails | null | undefined }) {
  if (!d) return null;
  return (
    <div className="mt-4 pt-4 border-t border-slate-100 space-y-2 text-sm">
      {d.matched_skills?.length > 0 && <p><span className="font-medium text-green-700">✅ Matched: </span>{d.matched_skills.join(", ")}</p>}
      {d.missing_skills?.length > 0 && <p><span className="font-medium text-amber-700">⚠️ Missing: </span>{d.missing_skills.join(", ")}</p>}
      <p className="text-xs text-slate-400">
        {d.method} · embedding similarity {d.embedding_similarity.toFixed(2)} (rank {d.embedding_rank}) · {d.embedder}
      </p>
    </div>
  );
}
