// frontend/app/dashboard/cold-email/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function ColdEmailPage() {
  const [company, setCompany]       = useState("");
  const [role, setRole]             = useState("");
  const [manager, setManager]       = useState("");
  const [notes, setNotes]           = useState("");
  const [loading, setLoading]       = useState(false);
  const [emails, setEmails]         = useState<any[]>([]);
  const [active, setActive]         = useState(0);

  async function handleGenerate() {
    if (!company.trim() || !role.trim()) return;
    setLoading(true);
    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/cold-email/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ company, role, manager_name: manager, notes }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      const data = await res.json();
      setEmails(data.emails || []);
      toast.success("3 cold email versions generated!");
    } catch (e: any) { toast.error(e.message || "Failed."); }
    finally { setLoading(false); }
  }

  const TONE_COLORS: Record<string, string> = {
    direct: "bg-blue-100 text-blue-800",
    warm: "bg-green-100 text-green-800",
    "value-focused": "bg-purple-100 text-purple-800",
  };

  return (
    <div>
      <Header title="📧 Cold Email Generator" subtitle="Personalised outreach emails that get replies" />
      <div className="p-6 max-w-4xl space-y-6">

        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
          <p className="text-sm text-blue-800 font-medium">💡 Cold emails bypass ATS entirely. A warm intro email to the hiring manager can get you interviews even when you haven't applied through the job portal.</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Target Company *</label>
              <input value={company} onChange={e => setCompany(e.target.value)} placeholder="Stripe"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Target Role *</label>
              <input value={role} onChange={e => setRole(e.target.value)} placeholder="Senior Software Engineer"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Hiring Manager Name (optional)</label>
            <input value={manager} onChange={e => setManager(e.target.value)} placeholder="John Smith — check LinkedIn for the hiring manager"
              className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Extra Context (optional)</label>
            <textarea value={notes} onChange={e => setNotes(e.target.value)} rows={3}
              placeholder="Mutual connection, recent company news, why you're specifically interested…"
              className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
          </div>
          <button onClick={handleGenerate} disabled={!company.trim() || !role.trim() || loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors">
            {loading ? "Writing emails…" : "📧 Generate 3 Email Versions"}
          </button>
        </div>

        {emails.length > 0 && (
          <div className="space-y-4">
            {/* Version selector */}
            <div className="flex gap-2">
              {emails.map((e: any, i: number) => (
                <button key={i} onClick={() => setActive(i)}
                  className={cn("flex-1 py-2.5 rounded-xl text-sm font-medium transition-colors border", active === i ? "bg-brand-600 border-brand-600 text-white" : "border-slate-200 text-slate-600 hover:bg-slate-50")}>
                  <span className={cn("text-xs px-2 py-0.5 rounded-full mr-1.5", TONE_COLORS[e.tone] || "bg-slate-100 text-slate-600")}>{e.tone}</span>
                  Version {i + 1}
                </button>
              ))}
            </div>

            {emails[active] && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
                {/* Subject */}
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-3">
                  <p className="text-xs font-bold text-slate-400 uppercase mb-1">Subject</p>
                  <p className="text-sm font-semibold text-slate-900">{emails[active].subject}</p>
                </div>

                {/* Body */}
                <div>
                  <p className="text-xs font-bold text-slate-400 uppercase mb-2">Email Body</p>
                  <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                    <p className="text-sm text-slate-800 whitespace-pre-wrap">{emails[active].body}</p>
                  </div>
                </div>

                {/* Meta */}
                <div className="flex items-center justify-between flex-wrap gap-3">
                  <div className="flex gap-3 text-xs text-slate-400">
                    <span>~{emails[active].word_count || "—"} words</span>
                    {emails[active].best_for && <span>Best for: {emails[active].best_for}</span>}
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => { navigator.clipboard.writeText(`Subject: ${emails[active].subject}\n\n${emails[active].body}`); toast.success("Copied!"); }}
                      className="text-xs bg-brand-600 text-white px-4 py-2 rounded-lg hover:bg-brand-700 transition-colors">📋 Copy Full Email</button>
                    <a href={`mailto:?subject=${encodeURIComponent(emails[active].subject)}&body=${encodeURIComponent(emails[active].body)}`}
                      className="text-xs border border-slate-200 text-slate-600 px-4 py-2 rounded-lg hover:bg-slate-50 transition-colors">📤 Open in Mail</a>
                  </div>
                </div>
              </div>
            )}

            {/* Tips */}
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
              <p className="text-xs font-bold text-slate-700 mb-2">📋 Cold Email Best Practices</p>
              <ul className="space-y-1">
                {["Send on Tuesday–Thursday between 9–11am","Follow up exactly once after 5 business days","Personalise the first line with something specific to them","Keep it under 150 words — shorter is better","Find the email at hunter.io or LinkedIn Sales Navigator"].map((tip, i) => (
                  <li key={i} className="text-xs text-slate-500">• {tip}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
