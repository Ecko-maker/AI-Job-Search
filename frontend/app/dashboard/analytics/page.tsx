// frontend/app/dashboard/analytics/page.tsx
"use client";
import { useState, useEffect } from "react";
import Header from "@/components/layout/Header";
import { analyticsApi } from "@/lib/api";
import { useTrackerStore } from "@/lib/store";
import { cn } from "@/lib/utils";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { toast } from "sonner";

const COLORS = ["#6366f1","#22c55e","#f59e0b","#ef4444","#8b5cf6","#06b6d4"];

export default function AnalyticsPage() {
  const [data, setData]       = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const applications          = useTrackerStore(s => s.applications);

  useEffect(() => {
    analyticsApi.all().then(r => { setData(r.data); setLoading(false); })
      .catch(() => { setLoading(false); toast.error("Failed to load analytics."); });
  }, []);

  if (loading) return <div className="p-10 text-center text-slate-400">Loading analytics…</div>;

  const summary = data?.summary || {};
  const byStatus = Object.entries(summary.by_status || {}).map(([k,v]) => ({ name: k.charAt(0).toUpperCase()+k.slice(1), value: v as number }));
  const topSkills = (data?.top_skills || []).slice(0,10);
  const skillsGap = (data?.skills_gap || []).slice(0,10);
  const overTime  = data?.over_time || [];

  return (
    <div>
      <Header title="📊 Analytics Dashboard" subtitle="Your job search performance at a glance" />
      <div className="p-6 max-w-6xl space-y-8">

        {/* Key Metrics */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {[
            { label:"Applications",   value: summary.total_tracked  || 0, color:"text-slate-900",  icon:"📋" },
            { label:"Applied",        value: summary.applied        || 0, color:"text-blue-600",   icon:"📤" },
            { label:"Interviews",     value: summary.interviews     || 0, color:"text-purple-600", icon:"🎯" },
            { label:"Offers",         value: summary.offers         || 0, color:"text-green-600",  icon:"🎉" },
            { label:"Response Rate",  value:`${summary.response_rate||0}%`, color: (summary.response_rate||0)>=20?"text-green-600":"text-amber-600", icon:"📈" },
          ].map(s => (
            <div key={s.label} className="bg-white border border-slate-200 rounded-2xl p-4 text-center shadow-sm">
              <div className="text-2xl mb-1">{s.icon}</div>
              <div className={cn("text-3xl font-bold", s.color)}>{s.value}</div>
              <div className="text-xs text-slate-400 mt-1">{s.label}</div>
            </div>
          ))}
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

          {/* Applications over time */}
          {overTime.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-4">📅 Applications Over Time</h3>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={overTime}>
                  <XAxis dataKey="week" tick={{ fontSize: 10 }} tickFormatter={w => w.split("-W")[1] ? `W${w.split("-W")[1]}` : w} />
                  <YAxis tick={{ fontSize: 10 }} allowDecimals={false} />
                  <Tooltip formatter={(v) => [v, "Applications"]} />
                  <Bar dataKey="count" fill="#6366f1" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Status breakdown pie */}
          {byStatus.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-4">🎯 Status Breakdown</h3>
              <div className="flex items-center gap-6">
                <ResponsiveContainer width={140} height={140}>
                  <PieChart>
                    <Pie data={byStatus} cx="50%" cy="50%" innerRadius={40} outerRadius={65} dataKey="value">
                      {byStatus.map((_,i) => <Cell key={i} fill={COLORS[i%COLORS.length]} />)}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="flex-1 space-y-2">
                  {byStatus.map((item,i) => (
                    <div key={item.name} className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <div className="w-2.5 h-2.5 rounded-full" style={{ background: COLORS[i%COLORS.length] }} />
                        <span className="text-xs text-slate-600">{item.name}</span>
                      </div>
                      <span className="text-xs font-bold text-slate-900">{item.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Skills Intelligence */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

          {/* Top skills */}
          {topSkills.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-1">🧠 Top Skills in Target Jobs</h3>
              <p className="text-xs text-slate-400 mb-4">Skills most frequently appearing in your matching jobs</p>
              <div className="space-y-2">
                {topSkills.map((item:any, i:number) => {
                  const pct = Math.round((item.count / topSkills[0].count) * 100);
                  return (
                    <div key={item.skill}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-slate-700 font-medium capitalize">{item.skill}</span>
                        <span className="text-slate-400">{item.count} jobs</span>
                      </div>
                      <div className="h-2 bg-slate-100 rounded-full">
                        <div className="h-full bg-brand-500 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Skills gap */}
          {skillsGap.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="font-bold text-slate-900 mb-1">🕳️ Skills Gap</h3>
              <p className="text-xs text-slate-400 mb-4">Skills your résumé is missing most often</p>
              <div className="space-y-2">
                {skillsGap.map((item:any) => {
                  const pct    = Math.round((item.frequency / skillsGap[0].frequency) * 100);
                  const urgency = pct >= 70 ? "🔴" : pct >= 40 ? "🟡" : "🟢";
                  return (
                    <div key={item.skill}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-slate-700 font-medium capitalize">{urgency} {item.skill}</span>
                        <span className="text-slate-400">{item.frequency} jobs</span>
                      </div>
                      <div className="h-2 bg-slate-100 rounded-full">
                        <div className="h-full bg-red-400 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
              <p className="text-xs text-slate-400 mt-3">🔴 Critical · 🟡 Important · 🟢 Nice to have</p>
            </div>
          )}
        </div>

        {/* Funnel */}
        {(data?.funnel||[]).length > 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <h3 className="font-bold text-slate-900 mb-4">🔽 Application Pipeline Funnel</h3>
            <div className="space-y-2 max-w-lg">
              {data.funnel.map((step:any, i:number) => (
                <div key={step.stage} className="flex items-center gap-4">
                  <div className="w-24 text-sm font-medium text-slate-700">{step.stage}</div>
                  <div className="flex-1 h-8 bg-slate-100 rounded-lg overflow-hidden">
                    <div className="h-full rounded-lg flex items-center px-3 text-white text-xs font-bold transition-all"
                      style={{ width:`${Math.max(step.pct||0,5)}%`, background: COLORS[i%COLORS.length] }}>
                      {step.count}
                    </div>
                  </div>
                  <div className="w-10 text-xs text-slate-400 text-right">{step.pct}%</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {applications.length === 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center">
            <div className="text-5xl mb-4">📊</div>
            <p className="font-bold text-slate-700 text-lg">No data yet</p>
            <p className="text-slate-400 text-sm mt-1">Start tracking applications to see your analytics.</p>
          </div>
        )}
      </div>
    </div>
  );
}
