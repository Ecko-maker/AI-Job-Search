// frontend/app/dashboard/resume/page.tsx
"use client";
import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { toast } from "sonner";
import Header from "@/components/layout/Header";
import { resumeApi, type TailorReport } from "@/lib/api";
import { useResumeStore } from "@/lib/store";
import { cn } from "@/lib/utils";
import { EXPERIMENTAL_ENABLED } from "@/lib/features";

type Tab = "upload"|"view"|"rewrite"|"tailor"|"cover"|"gap"|"bullets"|"formatter";

export default function ResumePage() {
  const [activeTab, setActiveTab]   = useState<Tab>("upload");
  const [uploading, setUploading]   = useState(false);
  const [result, setResult]         = useState<any>(null);
  const [report, setReport]         = useState<{ tab: Tab; data: TailorReport } | null>(null);
  const [targetRole, setTargetRole] = useState("");
  const [jobDesc, setJobDesc]       = useState("");
  const [output, setOutput]         = useState("");
  const [loading, setLoading]       = useState(false);
  const [bullets, setBullets]       = useState("");
  const [company, setCompany]       = useState("");
  const [title, setTitle]           = useState("");
  const addResume   = useResumeStore((s) => s.addResume);
  const activeResume= useResumeStore((s) => s.activeResume);
  const resumes     = useResumeStore((s) => s.resumes);

  const onDrop = useCallback(async (files: File[]) => {
    const file = files[0]; if (!file) return;
    setUploading(true);
    try {
      const res = await resumeApi.upload(file);
      setResult(res.data);
      addResume({ id: res.data.resume_id, filename: file.name, parsed_json: res.data.parsed, is_active: true, created_at: new Date().toISOString() });
      toast.success("✅ Résumé parsed!");
      setActiveTab("view");
    } catch (e: any) { toast.error(e.response?.data?.detail || "Upload failed."); }
    finally { setUploading(false); }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, accept: { "application/pdf": [".pdf"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"] }, maxFiles: 1 });

  // Rewrite, Tailor and Bullets all return a checker report (backend/tailoring).
  async function runChecked(tab: Tab, fn: () => Promise<{ data: TailorReport }>) {
    setLoading(true); setReport(null);
    try {
      const { data } = await fn();
      setReport({ tab, data });
      if (data.blocked_count) toast.warning(`${data.blocked_count} line(s) blocked for claims not in your résumé`);
      else toast.success("Every line traces back to your résumé");
    } catch (e: any) { toast.error(e.response?.data?.detail || "Request failed."); }
    finally { setLoading(false); }
  }

  async function callApi(fn: () => Promise<any>, key: string) {
    setLoading(true); setOutput("");
    try { const res = await fn(); setOutput(res.data[key] || JSON.stringify(res.data, null, 2)); }
    catch (e: any) { toast.error(e.response?.data?.detail || "Request failed."); }
    finally { setLoading(false); }
  }

  const allTabs: { id: Tab; label: string; experimental?: boolean }[] = [
    { id: "upload",    label: "⬆️ Upload"     }, { id: "view",      label: "🔍 View"         },
    { id: "rewrite",   label: "✍️ Rewrite"    }, { id: "tailor",    label: "🎯 Tailor"       },
    { id: "cover",     label: "📝 Cover Letter", experimental: true }, { id: "gap", label: "🕳️ Gap Analysis", experimental: true },
    { id: "bullets",   label: "💡 Bullets"    }, { id: "formatter", label: "🧹 ATS Format"   },
  ];
  const tabs = allTabs.filter((t) => EXPERIMENTAL_ENABLED || !t.experimental);

  // Match scores are per job (Jobs page); here we only show what was parsed.
  const parsed = result?.parsed || activeResume?.parsed_json;

  return (
    <div>
      <Header title="📄 Résumé Intelligence" subtitle="Parse, rewrite and tailor your résumé with AI" />
      <div className="p-6 max-w-5xl space-y-6">

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-100 p-1 rounded-xl overflow-x-auto">
          {tabs.map((t) => (
            <button key={t.id} onClick={() => setActiveTab(t.id)}
              className={cn("px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors",
                activeTab === t.id ? "bg-white shadow text-slate-900" : "text-slate-500 hover:text-slate-700")}>
              {t.label}
            </button>
          ))}
        </div>

        {/* UPLOAD */}
        {activeTab === "upload" && (
          <div {...getRootProps()} className={cn("border-2 border-dashed rounded-2xl p-16 text-center cursor-pointer transition-colors",
            isDragActive ? "border-brand-400 bg-brand-50" : "border-slate-200 hover:border-brand-300 bg-white")}>
            <input {...getInputProps()} />
            <div className="text-5xl mb-4">{uploading ? "⏳" : "📄"}</div>
            <p className="text-lg font-semibold text-slate-700">{uploading ? "Parsing with AI…" : isDragActive ? "Drop it here!" : "Drop your résumé here"}</p>
            <p className="text-slate-400 text-sm mt-1">PDF or DOCX · Max 10MB</p>
            {!uploading && <button className="mt-4 bg-brand-600 text-white px-5 py-2.5 rounded-xl text-sm font-medium hover:bg-brand-700 transition-colors">Browse Files</button>}
          </div>
        )}

        {/* VIEW (parsed résumé) */}
        {activeTab === "view" && parsed && (
          <div className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-6">
              <h3 className="font-bold text-slate-900">{parsed.contact?.name || activeResume?.filename}</h3>
              {parsed.summary && <p className="text-sm text-slate-600 mt-2">{parsed.summary}</p>}
            </div>
            <div className="grid md:grid-cols-2 gap-4">
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <h3 className="font-semibold text-sm text-slate-700 mb-2">🧰 Skills</h3>
                {Object.entries(parsed.skills || {}).filter(([, v]: any) => v?.length).map(([k, v]: any) => (
                  <p key={k} className="text-xs text-slate-600 mb-1"><span className="font-medium capitalize">{k}:</span> {v.join(", ")}</p>
                ))}
              </div>
              <div className="bg-white border border-slate-200 rounded-xl p-4">
                <h3 className="font-semibold text-sm text-slate-700 mb-2">💼 Experience</h3>
                {(parsed.experience || []).map((e: any, i: number) => (
                  <p key={i} className="text-xs text-slate-600 mb-1"><span className="font-medium">{e.title}</span> · {e.company} {e.start_date && `(${e.start_date}–${e.end_date || "present"})`}</p>
                ))}
              </div>
            </div>
            <p className="text-xs text-slate-400">Match scores are calculated per job on the Jobs page, each with the reason behind it.</p>
          </div>
        )}

        {/* REWRITE */}
        {activeTab === "rewrite" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">✍️ Checked Rewrite</h3><p className="text-sm text-slate-500 mt-1">Clearer wording for your existing experience. Every line must trace back to a line of your résumé; lines that add skills, titles, numbers or dates are blocked.</p></div>
            {!activeResume && <p className="text-amber-600 text-sm bg-amber-50 p-3 rounded-lg">⚠️ Upload a résumé first.</p>}
            <input value={targetRole} onChange={(e) => setTargetRole(e.target.value)} placeholder="Target role (optional), e.g. Backend Engineer"
              className="w-full border border-slate-200 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            <button onClick={() => runChecked("rewrite", () => resumeApi.rewrite(activeResume!.id, targetRole))} disabled={!activeResume || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Rewriting…" : "✨ Rewrite Résumé"}
            </button>
            {report?.tab === "rewrite" && <TailorReportView r={report.data} filename="resume_rewritten.txt" />}
          </div>
        )}

        {/* TAILOR */}
        {activeTab === "tailor" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">🎯 Tailor to a Job Description</h3><p className="text-sm text-slate-500 mt-1">Reorders and rewords your real experience for this job. Skills the job asks for that your résumé doesn't show are blocked, not added.</p></div>
            <textarea value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} rows={8} placeholder="Paste the full job description…" className="w-full border border-slate-200 rounded-xl p-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={() => runChecked("tailor", () => resumeApi.tailor(activeResume!.id, jobDesc))} disabled={!activeResume || !jobDesc.trim() || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Tailoring…" : "🎯 Tailor Résumé"}
            </button>
            {report?.tab === "tailor" && <TailorReportView r={report.data} filename="resume_tailored.txt" />}
          </div>
        )}

        {/* COVER LETTER */}
        {activeTab === "cover" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <h3 className="font-bold text-slate-900">📝 Cover Letter Generator</h3>
            <div className="grid grid-cols-2 gap-3">
              <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company name" className="border border-slate-200 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Job title" className="border border-slate-200 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <textarea value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} rows={6} placeholder="Paste job description…" className="w-full border border-slate-200 rounded-xl p-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={() => callApi(() => resumeApi.coverLetter(activeResume!.id, jobDesc, company, title), "cover_letter")} disabled={!activeResume || !jobDesc.trim() || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Writing…" : "📝 Generate Cover Letter"}
            </button>
            {output && <><div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-sm text-slate-700 whitespace-pre-wrap max-h-80 overflow-auto">{output}</div><a href={`data:text/plain,${encodeURIComponent(output)}`} download="cover_letter.txt" className="text-xs text-brand-600 hover:underline">⬇️ Download</a></>}
          </div>
        )}

        {/* GAP ANALYSIS */}
        {activeTab === "gap" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <h3 className="font-bold text-slate-900">🕳️ Gap Analysis</h3>
            <textarea value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} rows={6} placeholder="Paste job description…" className="w-full border border-slate-200 rounded-xl p-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={() => callApi(() => resumeApi.gapAnalysis(activeResume!.id, jobDesc), "gap_analysis")} disabled={!activeResume || !jobDesc.trim() || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Analysing…" : "🔍 Analyse Gap"}
            </button>
            {output && (
              <div className="space-y-3">
                {(() => { try { const g = typeof output === "string" ? JSON.parse(output) : output; return (
                  <><div className="text-center"><div className={cn("score-ring mx-auto", g.match_score >= 80 ? "border-green-500 text-green-600 bg-green-50" : "border-amber-500 text-amber-600 bg-amber-50")}>{g.match_score}</div><p className="font-medium mt-1">Match Score</p></div>
                  <div className="grid grid-cols-3 gap-3">
                    {[["✅ Matched","matched_skills","skill-tag-matched"],["❌ Missing (Required)","missing_required","skill-tag-missing"],["⚠️ Missing (Preferred)","missing_preferred","skill-tag"]].map(([label, key, cls]) => <div key={key}><p className="text-sm font-semibold text-slate-700 mb-2">{label}</p>{(g[key]||[]).map((s:string,i:number) => <span key={i} className={cls}>{s}</span>)}</div>)}
                  </div>
                  {g.recommendations?.length > 0 && <div><p className="font-semibold text-slate-700 mb-2">📋 Recommendations</p><ul className="space-y-1">{g.recommendations.map((r:string,i:number) => <li key={i} className="text-sm text-slate-600">• {r}</li>)}</ul></div>}</>
                ); } catch { return <pre className="text-xs">{output}</pre>; } })()}
              </div>
            )}
          </div>
        )}

        {/* BULLETS */}
        {activeTab === "bullets" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <h3 className="font-bold text-slate-900">💡 Bullet Point Improver</h3>
            <textarea value={bullets} onChange={(e) => setBullets(e.target.value)} rows={6} placeholder={"One bullet per line:\nManaged a team of engineers\nBuilt a reporting dashboard"} className="w-full border border-slate-200 rounded-xl p-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={() => {
              const bList = bullets.split("\n").filter(Boolean).map(b => b.replace(/^[-•]\s*/,"").trim());
              runChecked("bullets", () => resumeApi.improveBullets(bList));
            }} disabled={!bullets.trim() || loading} className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Improving…" : "⚡ Improve Bullets"}
            </button>
            {report?.tab === "bullets" && <TailorReportView r={report.data} filename="bullets.txt" />}
          </div>
        )}

        {/* ATS FORMATTER */}
        {activeTab === "formatter" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">🧹 ATS Formatter</h3><p className="text-sm text-slate-500 mt-1">Converts your résumé to clean ATS-safe plain text — removes tables, columns, and special characters.</p></div>
            <button onClick={() => callApi(() => resumeApi.formatAts(activeResume!.id), "formatted")} disabled={!activeResume || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Formatting…" : "🧹 Format for ATS"}
            </button>
            {output && <><div className="bg-slate-50 border border-slate-200 rounded-xl p-4 font-mono text-sm text-slate-700 whitespace-pre-wrap max-h-96 overflow-auto">{output}</div><a href={`data:text/plain,${encodeURIComponent(output)}`} download="resume_ats_safe.txt" className="text-xs text-brand-600 hover:underline">⬇️ Download .txt</a></>}
          </div>
        )}
      </div>
    </div>
  );
}


// Approved lines, then each blocked line with the claims that blocked it and
// the original line kept in its place. Download = approved + kept originals.
function TailorReportView({ r, filename }: { r: TailorReport; filename: string }) {
  const blocked = r.lines.filter(l => l.status === "blocked");
  return (
    <div className="space-y-3">
      <p className={cn("text-sm font-medium rounded-lg p-3", blocked.length ? "bg-amber-50 text-amber-800" : "bg-green-50 text-green-800")}>
        {blocked.length
          ? `⛔ Blocked ${blocked.length} of ${r.lines.length} lines for claims not in your résumé. Your original wording is kept for those.`
          : `✅ All ${r.lines.length} lines trace back to your résumé.`}
      </p>
      {blocked.map(l => (
        <div key={l.index} className="border border-red-200 bg-red-50/40 rounded-xl p-3 space-y-1">
          <p className="text-sm text-slate-500 line-through">{l.text}</p>
          {l.issues.map((i, k) => (
            <p key={k} className="text-xs text-red-700"><span className="font-semibold uppercase">{i.kind}</span> <code>{i.value}</code> — {i.detail}</p>
          ))}
          {l.source_text.length > 0 && <p className="text-xs text-slate-600">Kept instead: {l.source_text.join(" / ")}</p>}
        </div>
      ))}
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-sm text-slate-700 whitespace-pre-wrap max-h-96 overflow-auto">{r.final_text}</div>
      <a href={`data:text/plain,${encodeURIComponent(r.final_text)}`} download={filename} className="text-xs text-brand-600 hover:underline">⬇️ Download</a>
    </div>
  );
}
