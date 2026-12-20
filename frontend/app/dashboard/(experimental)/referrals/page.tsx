// frontend/app/dashboard/referrals/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function ReferralsPage() {
  const [company, setCompany] = useState("");
  const [role, setRole]       = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult]   = useState<any>(null);
  const [activeMsg, setActiveMsg] = useState<"linkedin"|"email">("linkedin");

  async function handleFind() {
    if (!company.trim() || !role.trim()) return;
    setLoading(true);
    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/referrals/strategy`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ company, role }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      setResult(await res.json());
      toast.success("Referral strategy ready!");
    } catch (e: any) { toast.error(e.message || "Failed."); }
    finally { setLoading(false); }
  }

  return (
    <div>
      <Header title="🤝 Referral Finder" subtitle="Get warm introductions — referrals are 4x more likely to get interviews" />
      <div className="p-6 max-w-4xl space-y-6">

        <div className="bg-green-50 border border-green-200 rounded-xl p-4">
          <p className="text-sm text-green-800 font-medium">🤝 Referred candidates are <strong>4x more likely</strong> to get an interview and <strong>2x more likely</strong> to get an offer. This tool gives you the exact strategy and outreach messages to get that referral.</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Target Company *</label>
              <input value={company} onChange={e => setCompany(e.target.value)} placeholder="Google, Stripe, Airbnb…"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Target Role *</label>
              <input value={role} onChange={e => setRole(e.target.value)} placeholder="Senior Software Engineer"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
          </div>
          <button onClick={handleFind} disabled={!company.trim() || !role.trim() || loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors">
            {loading ? "Building strategy…" : "🤝 Build Referral Strategy"}
          </button>
        </div>

        {result && (
          <div className="space-y-5">

            {/* Search Queries */}
            {result.search_queries?.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6">
                <h3 className="font-bold text-slate-900 mb-3">🔍 LinkedIn Search Queries</h3>
                <p className="text-xs text-slate-400 mb-3">Use these exact searches on LinkedIn to find people who can refer you:</p>
                <div className="space-y-2">
                  {result.search_queries.map((q: string, i: number) => (
                    <div key={i} className="flex items-center gap-3 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2.5">
                      <span className="font-mono text-sm text-slate-700 flex-1">{q}</span>
                      <button onClick={() => { navigator.clipboard.writeText(q); toast.success("Copied!"); }}
                        className="text-xs text-brand-600 hover:underline shrink-0">Copy</button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Outreach Messages */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6">
              <h3 className="font-bold text-slate-900 mb-3">💬 Outreach Messages</h3>
              <div className="flex gap-2 mb-4">
                {[{ id:"linkedin", label:"💼 LinkedIn Message" }, { id:"email", label:"📧 Email" }].map(t => (
                  <button key={t.id} onClick={() => setActiveMsg(t.id as any)}
                    className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-colors", activeMsg === t.id ? "bg-brand-600 text-white" : "border border-slate-200 text-slate-600 hover:bg-slate-50")}>
                    {t.label}
                  </button>
                ))}
              </div>
              {activeMsg === "linkedin" && result.outreach_message_linkedin && (
                <div>
                  <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                    <p className="text-sm text-slate-800 whitespace-pre-wrap">{result.outreach_message_linkedin}</p>
                  </div>
                  <button onClick={() => { navigator.clipboard.writeText(result.outreach_message_linkedin); toast.success("Copied!"); }}
                    className="mt-2 text-xs text-brand-600 hover:underline">📋 Copy message</button>
                </div>
              )}
              {activeMsg === "email" && result.outreach_message_email && (
                <div>
                  <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                    <p className="text-sm text-slate-800 whitespace-pre-wrap">{result.outreach_message_email}</p>
                  </div>
                  <button onClick={() => { navigator.clipboard.writeText(result.outreach_message_email); toast.success("Copied!"); }}
                    className="mt-2 text-xs text-brand-600 hover:underline">📋 Copy message</button>
                </div>
              )}
            </div>

            {/* Talking Points + What to Offer */}
            <div className="grid grid-cols-2 gap-4">
              {result.referral_talking_points?.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-xl p-5">
                  <h3 className="font-bold text-slate-900 text-sm mb-3">💬 Talking Points</h3>
                  <ul className="space-y-2">
                    {result.referral_talking_points.map((p: string, i: number) => (
                      <li key={i} className="text-xs text-slate-600 flex items-start gap-2"><span className="text-brand-500 mt-0.5">•</span>{p}</li>
                    ))}
                  </ul>
                </div>
              )}
              {result.what_to_offer_in_return?.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-xl p-5">
                  <h3 className="font-bold text-slate-900 text-sm mb-3">🎁 What to Offer in Return</h3>
                  <ul className="space-y-2">
                    {result.what_to_offer_in_return.map((o: string, i: number) => (
                      <li key={i} className="text-xs text-slate-600 flex items-start gap-2"><span className="text-green-500 mt-0.5">•</span>{o}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {/* Follow-up + Tips */}
            {result.follow_up_strategy && (
              <div className="bg-white border border-slate-200 rounded-xl p-5">
                <h3 className="font-bold text-slate-900 text-sm mb-2">🔄 Follow-Up Strategy</h3>
                <p className="text-sm text-slate-700">{result.follow_up_strategy}</p>
              </div>
            )}
            {result.estimated_success_rate && (
              <div className="bg-brand-50 border border-brand-200 rounded-xl p-4 text-center">
                <p className="text-xs text-brand-600 font-bold uppercase">Estimated Success Rate</p>
                <p className="text-2xl font-bold text-brand-700 mt-1">{result.estimated_success_rate}</p>
              </div>
            )}
            {result.tips?.length > 0 && (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                <p className="text-xs font-bold text-slate-700 mb-2">📋 Pro Tips</p>
                <ul className="space-y-1">{result.tips.map((t: string, i: number) => <li key={i} className="text-xs text-slate-500">• {t}</li>)}</ul>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
