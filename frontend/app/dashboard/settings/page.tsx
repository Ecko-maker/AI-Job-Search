// frontend/app/dashboard/settings/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { cn, tierLabel } from "@/lib/utils";
import { toast } from "sonner";

export default function SettingsPage() {
  const user    = useAuthStore(s => s.user);
  const setUser = useAuthStore(s => s.setUser);
  const [claudeKey, setClaudeKey]   = useState("");
  const [loading, setLoading]       = useState(false);
  const [showKey, setShowKey]       = useState(false);
  const tier = tierLabel(user?.tier ?? "free");

  async function handleSetKey() {
    if (!claudeKey.trim()) return;
    setLoading(true);
    try {
      await authApi.setClaudeKey(claudeKey.trim());
      const r = await authApi.me();
      setUser(r.data);
      toast.success("✅ Claude key saved! You now have unlimited access.");
      setClaudeKey("");
    } catch (e: any) { toast.error(e.response?.data?.detail || "Failed to save key."); }
    finally { setLoading(false); }
  }

  async function handleRemoveKey() {
    if (!confirm("Remove your Claude key and switch back to free tier?")) return;
    setLoading(true);
    try {
      await authApi.removeClaudeKey();
      const r = await authApi.me();
      setUser(r.data);
      toast.success("Key removed. Switched to free tier.");
    } catch { toast.error("Failed to remove key."); }
    finally { setLoading(false); }
  }

  async function handleUpgradePremium() {
    setLoading(true);
    try {
      await authApi.upgradePremium();
      const r = await authApi.me();
      setUser(r.data);
      toast.success("⭐ Upgraded to Premium! Claude AI is now active.");
    } catch (e: any) { toast.error(e.response?.data?.detail || "Upgrade failed."); }
    finally { setLoading(false); }
  }

  return (
    <div>
      <Header title="⚙️ Settings" subtitle="Manage your account and AI preferences" />
      <div className="p-6 max-w-2xl space-y-6">

        {/* Profile */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6">
          <h3 className="font-bold text-slate-900 mb-4">👤 Profile</h3>
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-full bg-brand-600 flex items-center justify-center text-2xl font-bold text-white">
              {(user?.name || user?.email || "U")[0].toUpperCase()}
            </div>
            <div>
              <p className="font-semibold text-slate-900">{user?.name || "—"}</p>
              <p className="text-sm text-slate-500">{user?.email}</p>
            </div>
          </div>
        </div>

        {/* Current Tier */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6">
          <h3 className="font-bold text-slate-900 mb-4">🤖 AI Tier</h3>
          <div className={cn("flex items-center justify-between p-4 rounded-xl border-2", tier.bg)}>
            <div>
              <p className={cn("font-bold text-lg", tier.color)}>{tier.label}</p>
              <p className="text-sm text-slate-500 mt-0.5">
                {user?.tier === "free"    && "Powered by Google Gemini · Good quality · Free forever"}
                {user?.tier === "premium" && "Powered by Claude Sonnet · Excellent quality · Your key used"}
                {user?.tier === "own_key" && "Powered by Claude Sonnet · Your Anthropic key · Unlimited"}
              </p>
            </div>
            {user?.has_own_key && (
              <button onClick={handleRemoveKey} disabled={loading} className="text-xs text-red-500 hover:text-red-700 border border-red-200 px-3 py-1.5 rounded-lg hover:bg-red-50 transition-colors">
                Remove Key
              </button>
            )}
          </div>

          {/* Daily quota */}
          {user?.quota && user.tier !== "own_key" && (
            <div className="mt-4">
              <p className="text-xs font-bold text-slate-500 uppercase mb-2">Daily Usage</p>
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(user.quota.quotas).map(([cat, q]) => (
                  <div key={cat} className="bg-slate-50 rounded-lg p-3">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-600 capitalize">{cat.replace("_"," ")}</span>
                      <span className="font-bold text-slate-900">{q.used}/{q.limit}</span>
                    </div>
                    <div className="h-1.5 bg-slate-200 rounded-full">
                      <div className={cn("h-full rounded-full", q.remaining===0?"bg-red-400":"bg-brand-500")}
                        style={{ width:`${Math.min(100,(q.used/q.limit)*100)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              <p className="text-xs text-slate-400 mt-2">Resets daily at midnight UTC</p>
            </div>
          )}
        </div>

        {/* Tier Options */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
          <h3 className="font-bold text-slate-900">⬆️ Upgrade Options</h3>

          {/* Mode 2 — Premium */}
          {user?.tier === "free" && (
            <div className="border-2 border-amber-200 bg-amber-50 rounded-xl p-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="font-bold text-amber-800">⭐ Premium — Claude AI</p>
                  <p className="text-sm text-amber-700 mt-1">Switch to Claude Sonnet for better results, live web search, and real-time salary data. Free for now.</p>
                  <ul className="mt-2 space-y-1">
                    {["More accurate ATS scoring","Live web search for company research","Real-time salary market data","More nuanced interview prep"].map(f => (
                      <li key={f} className="text-xs text-amber-700 flex items-center gap-1.5"><span className="text-amber-500">✓</span>{f}</li>
                    ))}
                  </ul>
                </div>
                <button onClick={handleUpgradePremium} disabled={loading}
                  className="shrink-0 bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white font-medium px-4 py-2 rounded-xl text-sm transition-colors">
                  {loading ? "…" : "Use Premium"}
                </button>
              </div>
            </div>
          )}

          {/* Mode 3 — Own Key */}
          <div className="border-2 border-purple-200 bg-purple-50 rounded-xl p-4">
            <p className="font-bold text-purple-800">🔑 Own Key — Unlimited Claude AI</p>
            <p className="text-sm text-purple-700 mt-1">Use your own Anthropic API key for unlimited access. You pay only for what you use (~$0.30/session).</p>
            <div className="mt-3 flex gap-2">
              <div className="relative flex-1">
                <input
                  type={showKey ? "text" : "password"}
                  value={claudeKey}
                  onChange={e => setClaudeKey(e.target.value)}
                  placeholder="sk-ant-api03-…"
                  className="w-full border border-purple-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400 bg-white pr-10"
                />
                <button onClick={() => setShowKey(!showKey)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 text-xs">
                  {showKey ? "Hide" : "Show"}
                </button>
              </div>
              <button onClick={handleSetKey} disabled={!claudeKey.trim()||loading}
                className="shrink-0 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white font-medium px-4 py-2.5 rounded-xl text-sm transition-colors">
                {loading ? "Verifying…" : "Save Key"}
              </button>
            </div>
            <p className="text-xs text-purple-600 mt-2">
              Get your free key at{" "}
              <a href="https://console.anthropic.com" target="_blank" rel="noopener noreferrer" className="underline font-medium">
                console.anthropic.com
              </a>
              {" "}— new accounts get free credits.
            </p>
          </div>
        </div>

        {/* Compare tiers */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6">
          <h3 className="font-bold text-slate-900 mb-4">📊 Tier Comparison</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100">
                  <th className="text-left py-2 px-3 text-xs font-bold text-slate-500 uppercase">Feature</th>
                  <th className="text-center py-2 px-3 text-xs font-bold text-green-700">🆓 Free</th>
                  <th className="text-center py-2 px-3 text-xs font-bold text-amber-700">⭐ Premium</th>
                  <th className="text-center py-2 px-3 text-xs font-bold text-purple-700">🔑 Own Key</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ["AI Provider",          "Gemini Flash","Claude Sonnet","Claude Sonnet"],
                  ["Daily Résumé Ops",     "5/day",       "10/day",       "Unlimited"],
                  ["Daily Job Scoring",    "10/day",      "20/day",       "Unlimited"],
                  ["Live Web Search",      "❌",           "✅",            "✅"],
                  ["Real-time Salary Data","❌",           "✅",            "✅"],
                  ["Cost to you",          "$0",          "$0 (for now)", "~$0.30/session"],
                ].map(([feature,...values]) => (
                  <tr key={feature as string} className="border-b border-slate-50">
                    <td className="py-2.5 px-3 text-slate-700 font-medium">{feature}</td>
                    {values.map((v,i) => <td key={i} className="py-2.5 px-3 text-center text-slate-600 text-xs">{v}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
