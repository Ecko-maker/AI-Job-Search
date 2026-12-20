// frontend/app/dashboard/salary/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function SalaryPage() {
  const [offer, setOffer]         = useState("");
  const [jobTitle, setJobTitle]   = useState("");
  const [location, setLocation]   = useState("");
  const [experience, setExperience] = useState(0);
  const [loading, setLoading]     = useState(false);
  const [result, setResult]       = useState<any>(null);
  const [activeScript, setActiveScript] = useState(0);

  async function handleAnalyze() {
    if (!offer.trim()) return;
    setLoading(true);
    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/salary/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ offer_text: offer, job_title: jobTitle, location, experience_years: experience }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      setResult(await res.json());
      toast.success("Offer analysed!");
    } catch (e: any) { toast.error(e.message || "Failed."); }
    finally { setLoading(false); }
  }

  const assessmentColor = (a: string) =>
    a === "above_market" ? "text-green-700 bg-green-100" : a === "below_market" ? "text-red-700 bg-red-100" : "text-amber-700 bg-amber-100";

  return (
    <div>
      <Header title="💰 Salary Negotiation Coach" subtitle="Analyse your offer and get word-for-word negotiation scripts" />
      <div className="p-6 max-w-4xl space-y-6">

        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <input value={jobTitle} onChange={e => setJobTitle(e.target.value)} placeholder="Job title"
              className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            <input value={location} onChange={e => setLocation(e.target.value)} placeholder="Location (e.g. New York, NY)"
              className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Years of Experience: <span className="font-bold text-brand-600">{experience}</span></label>
            <input type="range" min={0} max={20} value={experience} onChange={e => setExperience(parseInt(e.target.value))}
              className="w-full accent-brand-600" />
          </div>
          <textarea value={offer} onChange={e => setOffer(e.target.value)} rows={6}
            placeholder={"Paste your offer details here:\n\nBase Salary: $120,000\nBonus: 10% target\nEquity: 0.05% over 4 years\nPTO: 15 days\nHealth: Full coverage\nStart date: Jan 15, 2025"}
            className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
          <button onClick={handleAnalyze} disabled={!offer.trim() || loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors">
            {loading ? "Analysing…" : "💰 Analyse My Offer"}
          </button>
        </div>

        {result && (
          <div className="space-y-5">
            {/* Market comparison */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6">
              <h3 className="font-bold text-slate-900 mb-4">📊 Market Comparison</h3>
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div className="space-y-2">
                  <div className="flex items-center gap-3">
                    <span className="text-sm text-slate-500 w-24">Your Offer</span>
                    <span className="font-bold text-slate-900 text-lg">{result.offered_salary}</span>
                    <span className={cn("text-xs font-bold px-2.5 py-1 rounded-full", assessmentColor(result.assessment))}>
                      {result.assessment?.replace(/_/g," ").toUpperCase()}
                    </span>
                  </div>
                  {[["Market Low", result.market_low],["Market Mid", result.market_mid],["Market High", result.market_high]].map(([l,v]) => v && (
                    <div key={l as string} className="flex items-center gap-3">
                      <span className="text-sm text-slate-400 w-24">{l}</span>
                      <span className="text-sm font-medium text-slate-700">{v}</span>
                    </div>
                  ))}
                </div>
                {result.counter_offer_range && (
                  <div className="bg-brand-50 border border-brand-200 rounded-xl p-4 text-center">
                    <p className="text-xs text-brand-600 font-bold uppercase mb-1">Recommended Counter</p>
                    <p className="text-2xl font-bold text-brand-700">{result.counter_offer_range}</p>
                  </div>
                )}
              </div>
              {result.overall_advice && <p className="text-sm text-slate-700 bg-slate-50 rounded-xl p-4 mt-4">{result.overall_advice}</p>}
            </div>

            {/* Negotiation Scripts */}
            {result.negotiation_scripts?.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6">
                <h3 className="font-bold text-slate-900 mb-4">💬 Negotiation Scripts</h3>
                <div className="flex gap-2 mb-4">
                  {result.negotiation_scripts.map((s: any, i: number) => (
                    <button key={i} onClick={() => setActiveScript(i)}
                      className={cn("px-3 py-1.5 rounded-lg text-sm font-medium transition-colors", activeScript === i ? "bg-brand-600 text-white" : "border border-slate-200 text-slate-600 hover:bg-slate-50")}>
                      {s.tone?.charAt(0).toUpperCase() + s.tone?.slice(1) || `Script ${i+1}`}
                    </button>
                  ))}
                </div>
                {result.negotiation_scripts[activeScript] && (
                  <div>
                    <p className="text-xs font-bold text-slate-500 uppercase mb-2">Scenario: {result.negotiation_scripts[activeScript].scenario}</p>
                    <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                      <p className="text-sm text-slate-800 whitespace-pre-wrap italic">&ldquo;{result.negotiation_scripts[activeScript].script}&rdquo;</p>
                    </div>
                    <button onClick={() => { navigator.clipboard.writeText(result.negotiation_scripts[activeScript].script); toast.success("Copied!"); }}
                      className="mt-2 text-xs text-brand-600 hover:underline">📋 Copy script</button>
                  </div>
                )}
              </div>
            )}

            {/* Benefits + Talking Points */}
            <div className="grid grid-cols-2 gap-4">
              {result.benefits_to_negotiate?.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-xl p-4">
                  <h3 className="font-bold text-slate-900 text-sm mb-3">🎁 Benefits to Negotiate</h3>
                  <ul className="space-y-1">{result.benefits_to_negotiate.map((b: string, i: number) => <li key={i} className="text-xs text-slate-600">• {b}</li>)}</ul>
                </div>
              )}
              {result.red_flags_in_offer?.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-xl p-4">
                  <h3 className="font-bold text-red-600 text-sm mb-3">🚩 Red Flags</h3>
                  <ul className="space-y-1">{result.red_flags_in_offer.map((f: string, i: number) => <li key={i} className="text-xs text-slate-600">• {f}</li>)}</ul>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
