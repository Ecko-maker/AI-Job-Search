// frontend/app/dashboard/alerts/page.tsx
"use client";
import { useState, useEffect } from "react";
import Header from "@/components/layout/Header";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function AlertsPage() {
  const [keywords, setKeywords] = useState("");
  const [location, setLocation] = useState("");
  const [email, setEmail]       = useState("");
  const [frequency, setFrequency] = useState("daily");
  const [loading, setLoading]   = useState(false);
  const [alerts, setAlerts]     = useState<any[]>([]);

  async function apiFetch(method: string, path: string, body?: any) {
    const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}${path}`, {
      method,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Request failed");
    return res.json();
  }

  useEffect(() => {
    apiFetch("GET", "/alerts/list").then(setAlerts).catch(() => {});
  }, []);

  async function handleCreate() {
    if (!keywords.trim() || !email.trim()) return;
    setLoading(true);
    try {
      const data = await apiFetch("POST", "/alerts/create", { keywords, location, email, frequency });
      setAlerts(prev => [data, ...prev]);
      setKeywords(""); setLocation(""); setEmail("");
      toast.success("✅ Job alert created! You'll receive your first email within 24 hours.");
    } catch (e: any) { toast.error(e.message || "Failed."); }
    finally { setLoading(false); }
  }

  async function handleToggle(id: string, isActive: boolean) {
    try {
      await apiFetch("PATCH", `/alerts/${id}/toggle`, { is_active: !isActive });
      setAlerts(prev => prev.map(a => a.id === id ? { ...a, is_active: !isActive } : a));
      toast.success(isActive ? "Alert paused." : "Alert activated!");
    } catch { toast.error("Failed."); }
  }

  async function handleDelete(id: string) {
    if (!confirm("Delete this alert?")) return;
    try {
      await apiFetch("DELETE", `/alerts/${id}`);
      setAlerts(prev => prev.filter(a => a.id !== id));
      toast.success("Alert deleted.");
    } catch { toast.error("Failed."); }
  }

  return (
    <div>
      <Header title="🔔 Job Alerts" subtitle="Daily emails with your top-ranked job matches and why they fit" />
      <div className="p-6 max-w-3xl space-y-6">

        <div className="bg-brand-50 border border-brand-200 rounded-xl p-4">
          <p className="text-sm text-brand-800 font-medium">🔔 Set up keywords and get a daily email with jobs that score 90+ against your résumé — all filtered and ready for you to apply.</p>
        </div>

        {/* Create Alert */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <h3 className="font-bold text-slate-900">➕ Create New Alert</h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Keywords *</label>
              <input value={keywords} onChange={e => setKeywords(e.target.value)} placeholder="Senior Engineer, Python, AWS"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Location (optional)</label>
              <input value={location} onChange={e => setLocation(e.target.value)} placeholder="New York, Remote"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Email Address *</label>
              <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com"
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-500 uppercase mb-1.5">Frequency</label>
              <select value={frequency} onChange={e => setFrequency(e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 bg-white">
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </div>
          </div>
          <button onClick={handleCreate} disabled={!keywords.trim() || !email.trim() || loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors">
            {loading ? "Creating…" : "🔔 Create Alert"}
          </button>
        </div>

        {/* Existing Alerts */}
        <div>
          <h3 className="font-bold text-slate-900 mb-3">Your Alerts ({alerts.length})</h3>
          {alerts.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center">
              <div className="text-4xl mb-3">🔔</div>
              <p className="font-semibold text-slate-700">No alerts yet</p>
              <p className="text-sm text-slate-400 mt-1">Create your first alert above to start receiving daily job matches.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {alerts.map((alert: any) => (
                <div key={alert.id} className={cn("bg-white border-2 rounded-2xl p-5", alert.is_active ? "border-brand-200" : "border-slate-200 opacity-60")}>
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h4 className="font-bold text-slate-900">{alert.keywords}</h4>
                        <span className={cn("text-xs font-bold px-2.5 py-0.5 rounded-full", alert.is_active ? "bg-green-100 text-green-700" : "bg-slate-100 text-slate-500")}>
                          {alert.is_active ? "🟢 Active" : "⏸ Paused"}
                        </span>
                        <span className="text-xs bg-slate-100 text-slate-600 px-2.5 py-0.5 rounded-full">{alert.frequency}</span>
                      </div>
                      <div className="flex items-center gap-4 mt-2 text-xs text-slate-400">
                        <span>📍 {alert.location || "Anywhere"}</span>
                        <span>📧 {alert.email}</span>
                        {alert.last_run_at && <span>Last sent: {new Date(alert.last_run_at).toLocaleDateString()}</span>}
                      </div>
                    </div>
                    <div className="flex gap-2 shrink-0">
                      <button onClick={() => handleToggle(alert.id, alert.is_active)}
                        className={cn("text-xs px-3 py-1.5 rounded-lg border transition-colors font-medium", alert.is_active ? "border-amber-200 text-amber-600 hover:bg-amber-50" : "border-green-200 text-green-600 hover:bg-green-50")}>
                        {alert.is_active ? "⏸ Pause" : "▶ Resume"}
                      </button>
                      <button onClick={() => handleDelete(alert.id)} className="text-xs px-3 py-1.5 rounded-lg border border-red-200 text-red-500 hover:bg-red-50 transition-colors">Delete</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
