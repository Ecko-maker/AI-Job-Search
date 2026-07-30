// frontend/app/dashboard/linkedin/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { useAuthStore } from "@/lib/store";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function LinkedInPage() {
  const [profile, setProfile]     = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [loading, setLoading]     = useState(false);
  const [result, setResult]       = useState<any>(null);
  const [activeTab, setActiveTab] = useState("headline");
  const user = useAuthStore(s => s.user);

  async function handleOptimize() {
    if (!profile.trim()) return;
    setLoading(true);
    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/linkedin/optimize`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ profile_text: profile, target_role: targetRole }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Request failed");
      const data = await res.json();
      setResult(data);
      toast.success("LinkedIn profile optimized!");
    } catch (e: any) { toast.error(e.message || "Failed."); }
    finally { setLoading(false); }
  }

  const tabs = [
    { id:"headline", label:"✍️ Headline" },
    { id:"summary",  label:"📝 Summary"  },
    { id:"skills",   label:"🧠 Skills"   },
    { id:"tips",     label:"💡 Tips"     },
  ];

  return (
    <div>
      <Header title="💼 LinkedIn Optimizer" subtitle="Rewrite your profile for maximum recruiter visibility" />
      <div className="p-6 max-w-4xl space-y-6">

        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4">
          <p className="text-sm text-amber-800 font-medium">💡 How to use: Go to your LinkedIn profile → click "More" → "Save to PDF" → copy the text here, or simply paste your profile sections manually.</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1.5">Target Role</label>
            <input value={targetRole} onChange={e => setTargetRole(e.target.value)} placeholder="e.g. Senior Software Engineer, Product Manager…"
              className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1.5">Your LinkedIn Profile Text</label>
            <textarea value={profile} onChange={e => setProfile(e.target.value)} rows={10}
              placeholder={"Paste your LinkedIn profile here:\n\nYour Name\nCurrent Title at Company\n\nAbout\n[your summary...]\n\nExperience\n[your jobs...]\n\nSkills\n[your skills...]"}
              className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
          </div>
          <button onClick={handleOptimize} disabled={!profile.trim() || loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors">
            {loading ? "Optimizing…" : "💼 Optimize My Profile"}
          </button>
        </div>

        {result && (
          <div className="space-y-4">
            {/* Score comparison */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5">
              <h3 className="font-bold text-slate-900 mb-4">📈 SEO Score Improvement</h3>
              <div className="flex items-center gap-8">
                <div className="text-center">
                  <div className="text-3xl font-bold text-red-500">{result.seo_score_before}</div>
                  <div className="text-xs text-slate-400 mt-1">Before</div>
                </div>
                <div className="text-2xl text-slate-400">→</div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-600">{result.seo_score_after}</div>
                  <div className="text-xs text-slate-400 mt-1">After</div>
                </div>
                <div className="flex-1 bg-green-50 border border-green-200 rounded-xl p-3">
                  <p className="text-sm font-semibold text-green-800">+{result.seo_score_after - result.seo_score_before} point improvement</p>
                  <p className="text-xs text-green-600 mt-0.5">Your profile will rank higher in recruiter searches</p>
                </div>
              </div>
            </div>

            {/* Tabs */}
            <div className="flex gap-1 bg-slate-100 p-1 rounded-xl w-fit">
              {tabs.map(t => (
                <button key={t.id} onClick={() => setActiveTab(t.id)}
                  className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-colors", activeTab === t.id ? "bg-white shadow text-slate-900" : "text-slate-500 hover:text-slate-700")}>
                  {t.label}
                </button>
              ))}
            </div>

            {activeTab === "headline" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-5">
                <h3 className="font-bold text-slate-900 mb-3">✍️ Optimized Headline</h3>
                <div className="bg-brand-50 border border-brand-200 rounded-xl p-4">
                  <p className="text-slate-900 font-medium text-lg">{result.headline}</p>
                </div>
                <button onClick={() => { navigator.clipboard.writeText(result.headline); toast.success("Copied!"); }}
                  className="mt-3 text-xs text-brand-600 hover:underline">📋 Copy to clipboard</button>
              </div>
            )}

            {activeTab === "summary" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-5">
                <h3 className="font-bold text-slate-900 mb-3">📝 Optimized Summary (About Section)</h3>
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                  <p className="text-sm text-slate-700 whitespace-pre-wrap">{result.summary}</p>
                </div>
                <button onClick={() => { navigator.clipboard.writeText(result.summary); toast.success("Copied!"); }}
                  className="mt-3 text-xs text-brand-600 hover:underline">📋 Copy to clipboard</button>
              </div>
            )}

            {activeTab === "skills" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
                <div>
                  <h3 className="font-bold text-slate-900 mb-3">🧠 Skills to Add</h3>
                  <div className="flex flex-wrap gap-2">
                    {(result.skills_to_add || []).map((s: string, i: number) => (
                      <span key={i} className="bg-green-100 text-green-800 text-xs font-medium px-3 py-1 rounded-full">+ {s}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 mb-3">🔑 Keywords to Include</h3>
                  <div className="flex flex-wrap gap-2">
                    {(result.keywords_to_include || []).map((k: string, i: number) => (
                      <span key={i} className="bg-brand-100 text-brand-800 text-xs font-medium px-3 py-1 rounded-full">{k}</span>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {activeTab === "tips" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-5">
                <h3 className="font-bold text-slate-900 mb-3">💡 Profile Improvement Tips</h3>
                <div className="space-y-3">
                  {(result.profile_tips || []).map((tip: string, i: number) => (
                    <div key={i} className="flex items-start gap-3 p-3 bg-slate-50 rounded-xl">
                      <span className="text-brand-600 font-bold text-sm shrink-0">{i + 1}.</span>
                      <p className="text-sm text-slate-700">{tip}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
