// frontend/app/dashboard/resume/page.tsx
"use client";
import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { toast } from "sonner";
import Header from "@/components/layout/Header";
import { resumeApi } from "@/lib/api";
import { useResumeStore } from "@/lib/store";
import { cn, atsScoreColor } from "@/lib/utils";

type Tab = "upload"|"view"|"rewrite"|"tailor"|"cover"|"gap"|"bullets"|"formatter";

export default function ResumePage() {
  const [activeTab, setActiveTab]   = useState<Tab>("upload");
  const [uploading, setUploading]   = useState(false);
  const [result, setResult]         = useState<any>(null);
  const [streaming, setStreaming]   = useState("");
  const [isStreaming, setIsStreaming]= useState(false);
  const [jobDesc, setJobDesc]       = useState("");
  const [output, setOutput]         = useState("");
  const [loading, setLoading]       = useState(false);
  const [bullets, setBullets]       = useState("");
  const [bulletResults, setBulletResults] = useState<any[]>([]);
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
      addResume({ id: res.data.resume_id, filename: file.name, ats_score: res.data.ats?.overall_score, ats_breakdown: res.data.ats, parsed_json: res.data.parsed, is_active: true, created_at: new Date().toISOString() });
      toast.success("✅ Résumé parsed and scored!");
      setActiveTab("view");
    } catch (e: any) { toast.error(e.response?.data?.detail || "Upload failed."); }
    finally { setUploading(false); }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, accept: { "application/pdf": [".pdf"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"] }, maxFiles: 1 });

  async function handleRewrite() {
    if (!activeResume) return;
    setIsStreaming(true); setStreaming("");
    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/resume/rewrite/stream`, {
        method: "POST", headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ resume_id: activeResume.id }),
      });
      const reader = res.body!.getReader(); const dec = new TextDecoder(); let full = "";
      while (true) {
        const { done, value } = await reader.read(); if (done) break;
        const chunk = dec.decode(value, { stream: true }); full += chunk; setStreaming(full);
      }
    } catch { toast.error("Rewrite failed."); }
    finally { setIsStreaming(false); }
  }

  async function callApi(fn: () => Promise<any>, key: string) {
    setLoading(true); setOutput("");
    try { const res = await fn(); setOutput(res.data[key] || JSON.stringify(res.data, null, 2)); }
    catch (e: any) { toast.error(e.response?.data?.detail || "Request failed."); }
    finally { setLoading(false); }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: "upload",    label: "⬆️ Upload"     }, { id: "view",      label: "🔍 View & Score" },
    { id: "rewrite",   label: "✍️ Rewrite"    }, { id: "tailor",    label: "🎯 Tailor"       },
    { id: "cover",     label: "📝 Cover Letter"}, { id: "gap",       label: "🕳️ Gap Analysis" },
    { id: "bullets",   label: "💡 Bullets"    }, { id: "formatter", label: "🧹 ATS Format"   },
  ];

  const ats = result?.ats || activeResume?.ats_breakdown;
  const score = ats?.overall_score ?? 0;

  return (
    <div>
      <Header title="📄 Résumé Intelligence" subtitle="Parse, score, rewrite and tailor your résumé with AI" />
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

        {/* VIEW & SCORE */}
        {activeTab === "view" && (ats || result) && (
          <div className="space-y-6">
            <div className="bg-white border border-slate-200 rounded-2xl p-6 flex items-start gap-6">
              <div className="text-center shrink-0">
                <div className={cn("score-ring-lg mx-auto", score >= 85 ? "border-green-500 text-green-600 bg-green-50" : score >= 70 ? "border-blue-500 text-blue-600 bg-blue-50" : "border-red-500 text-red-600 bg-red-50")}>{score}</div>
                <p className="font-bold mt-1 text-slate-700">Grade {ats?.grade}</p>
              </div>
              <div className="flex-1 space-y-2">
                {Object.entries(ats?.breakdown || {}).map(([key, val]: any) => {
                  const pct = Math.round((val.score / val.max) * 100);
                  return (
                    <div key={key}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-600">{key.replace(/_/g," ").replace(/\b\w/g, (c: string) => c.toUpperCase())}</span>
                        <span className="font-medium text-slate-900">{val.score}/{val.max}</span>
                      </div>
                      <div className="h-1.5 bg-slate-100 rounded-full"><div className={cn("h-full rounded-full", pct >= 80 ? "bg-green-500" : pct >= 50 ? "bg-yellow-400" : "bg-red-400")} style={{ width: `${pct}%` }} /></div>
                    </div>
                  );
                })}
              </div>
            </div>
            <div className="grid grid-cols-3 gap-4">
              {["strengths","weaknesses","quick_wins"].map((k) => (
                <div key={k} className="bg-white border border-slate-200 rounded-xl p-4">
                  <h3 className="font-semibold text-sm text-slate-700 mb-2">{k === "strengths" ? "✅ Strengths" : k === "weaknesses" ? "⚠️ Weaknesses" : "⚡ Quick Wins"}</h3>
                  <ul className="space-y-1">{(ats?.[k] || []).map((item: string, i: number) => <li key={i} className="text-xs text-slate-600">• {item}</li>)}</ul>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* REWRITE */}
        {activeTab === "rewrite" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <div><h3 className="font-bold text-slate-900">✍️ AI-Powered Rewrite</h3><p className="text-sm text-slate-500 mt-1">Claude/Gemini rewrites your résumé with strong action verbs, quantified achievements, and ATS-safe formatting.</p></div>
            {!activeResume && <p className="text-amber-600 text-sm bg-amber-50 p-3 rounded-lg">⚠️ Upload a résumé first.</p>}
            <button onClick={handleRewrite} disabled={!activeResume || isStreaming}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {isStreaming ? "Rewriting…" : "✨ Rewrite Résumé"}
            </button>
            {(streaming || isStreaming) && (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 font-mono text-sm text-slate-700 whitespace-pre-wrap max-h-96 overflow-auto">
                {streaming}{isStreaming && <span className="streaming-cursor" />}
              </div>
            )}
            {streaming && !isStreaming && <a href={`data:text/plain,${encodeURIComponent(streaming)}`} download="resume_rewritten.txt" className="inline-block text-xs text-brand-600 hover:underline">⬇️ Download</a>}
          </div>
        )}

        {/* TAILOR */}
        {activeTab === "tailor" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
            <h3 className="font-bold text-slate-900">🎯 Tailor to a Job Description</h3>
            <textarea value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} rows={8} placeholder="Paste the full job description…" className="w-full border border-slate-200 rounded-xl p-3 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={() => callApi(() => resumeApi.tailor(activeResume!.id, jobDesc), "tailored")} disabled={!activeResume || !jobDesc.trim() || loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Tailoring…" : "🎯 Tailor Résumé"}
            </button>
            {output && <><div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-sm text-slate-700 whitespace-pre-wrap max-h-96 overflow-auto">{output}</div><a href={`data:text/plain,${encodeURIComponent(output)}`} download="resume_tailored.txt" className="text-xs text-brand-600 hover:underline">⬇️ Download</a></>}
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
            <button onClick={async () => {
              const bList = bullets.split("\n").filter(Boolean).map(b => b.replace(/^[-•]\s*/,"").trim());
              setLoading(true);
              try { const res = await resumeApi.improveBullets(bList); setBulletResults(res.data.improved_bullets || []); }
              catch { toast.error("Failed."); } finally { setLoading(false); }
            }} disabled={!bullets.trim() || loading} className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading ? "Improving…" : "⚡ Improve Bullets"}
            </button>
            {bulletResults.map((item, i) => (
              <div key={i} className="border border-slate-200 rounded-xl p-4 space-y-2">
                <p className="text-xs text-slate-400 uppercase font-semibold">Before</p>
                <p className="text-sm text-slate-600">• {item.original}</p>
                <p className="text-xs text-green-600 uppercase font-semibold">After</p>
                <p className="text-sm text-slate-900 font-medium">• {item.improved}</p>
                <p className="text-xs text-slate-400 italic">💡 {item.reason}</p>
              </div>
            ))}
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
