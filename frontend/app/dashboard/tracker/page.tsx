// frontend/app/dashboard/tracker/page.tsx
"use client";
import { useState, useEffect } from "react";
import Header from "@/components/layout/Header";
import { trackerApi } from "@/lib/api";
import { useTrackerStore } from "@/lib/store";
import { cn, statusColor, formatDate, formatSalary } from "@/lib/utils";
import { toast } from "sonner";

const STATUSES = ["saved","applied","interview","offer","rejected","withdrawn"];
const STATUS_EMOJI: Record<string,string> = { saved:"📌", applied:"📤", interview:"🎯", offer:"🎉", rejected:"❌", withdrawn:"🚫" };
const STATUS_LABELS: Record<string,string> = { saved:"Saved", applied:"Applied", interview:"Interview", offer:"Offer", rejected:"Rejected", withdrawn:"Withdrawn" };

export default function TrackerPage() {
  const { applications, setApplications, updateStatus, removeApplication } = useTrackerStore();
  const [loading, setLoading]     = useState(true);
  const [activeTab, setActiveTab] = useState<"kanban"|"table">("kanban");
  const [editNotes, setEditNotes] = useState<Record<string,string>>({});
  const [showAddInterview, setShowAddInterview] = useState<string|null>(null);
  const [interview, setInterview] = useState({ scheduled_at:"", format:"video", round:1, location_or_link:"", interviewer:"" });

  useEffect(() => {
    trackerApi.list().then(r => { setApplications(r.data); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  async function handleStatusChange(appId: string, newStatus: string) {
    try {
      await trackerApi.updateStatus(appId, newStatus);
      updateStatus(appId, newStatus);
      toast.success(`Moved to ${STATUS_LABELS[newStatus]}`);
    } catch { toast.error("Failed to update status."); }
  }

  async function handleSaveNotes(appId: string) {
    try {
      await trackerApi.updateNotes(appId, editNotes[appId] || "");
      toast.success("Notes saved!");
    } catch { toast.error("Failed to save notes."); }
  }

  async function handleDelete(appId: string) {
    if (!confirm("Remove this application?")) return;
    try {
      await trackerApi.delete(appId);
      removeApplication(appId);
      toast.success("Removed.");
    } catch { toast.error("Failed to delete."); }
  }

  async function handleAddInterview(appId: string) {
    try {
      await trackerApi.addInterview({ ...interview, application_id: appId });
      updateStatus(appId, "interview");
      toast.success("Interview logged!");
      setShowAddInterview(null);
      setInterview({ scheduled_at:"", format:"video", round:1, location_or_link:"", interviewer:"" });
      const r = await trackerApi.list(); setApplications(r.data);
    } catch { toast.error("Failed to log interview."); }
  }

  const buckets = STATUSES.reduce((acc, s) => {
    acc[s] = applications.filter(a => a.status === s);
    return acc;
  }, {} as Record<string, typeof applications>);

  const stats = {
    total: applications.length,
    applied: applications.filter(a => ["applied","interview","offer","rejected"].includes(a.status)).length,
    interviews: applications.filter(a => a.status === "interview").length,
    offers: applications.filter(a => a.status === "offer").length,
  };

  if (loading) return <div className="p-10 text-center text-slate-400">Loading tracker…</div>;

  return (
    <div>
      <Header title="🗂️ Application Tracker" subtitle="Track every application through your pipeline" />
      <div className="p-6 space-y-6 max-w-full">

        {/* Stats */}
        <div className="grid grid-cols-4 gap-4">
          {[
            { label:"Total Tracked", value:stats.total,      color:"text-slate-900" },
            { label:"Applied",       value:stats.applied,    color:"text-blue-600"  },
            { label:"Interviews",    value:stats.interviews, color:"text-purple-600"},
            { label:"Offers",        value:stats.offers,     color:"text-green-600" },
          ].map(s => (
            <div key={s.label} className="bg-white border border-slate-200 rounded-xl p-4 text-center shadow-sm">
              <div className={cn("text-3xl font-bold", s.color)}>{s.value}</div>
              <div className="text-xs text-slate-400 mt-1">{s.label}</div>
            </div>
          ))}
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-100 p-1 rounded-xl w-fit">
          {[{ id:"kanban", label:"🗂️ Kanban" },{ id:"table", label:"📋 Table" }].map(t => (
            <button key={t.id} onClick={() => setActiveTab(t.id as any)}
              className={cn("px-4 py-2 rounded-lg text-sm font-medium transition-colors",
                activeTab===t.id ? "bg-white shadow text-slate-900" : "text-slate-500 hover:text-slate-700")}>
              {t.label}
            </button>
          ))}
        </div>

        {applications.length === 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center">
            <div className="text-5xl mb-4">🗂️</div>
            <p className="font-bold text-slate-700 text-lg">No applications yet</p>
            <p className="text-slate-400 text-sm mt-1">Search for jobs and save them to start tracking.</p>
          </div>
        )}

        {/* KANBAN */}
        {activeTab === "kanban" && applications.length > 0 && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {STATUSES.map(status => (
              <div key={status} className="bg-slate-50 border border-slate-200 rounded-2xl p-3 min-h-48">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-bold text-slate-700">{STATUS_EMOJI[status]} {STATUS_LABELS[status]}</span>
                  <span className="text-xs bg-white border border-slate-200 rounded-full px-2 py-0.5 font-bold text-slate-500">{buckets[status].length}</span>
                </div>
                {buckets[status].map(app => (
                  <div key={app.id} className="bg-white border border-slate-200 rounded-xl p-3 mb-2 shadow-sm">
                    <p className="font-semibold text-slate-900 text-xs leading-tight">{app.job?.title}</p>
                    <p className="text-slate-400 text-xs mt-0.5 truncate">{app.job?.company}</p>
                    {app.job?.match_score != null && <span className="text-xs font-bold text-green-700 bg-green-50 px-1.5 py-0.5 rounded mt-1 inline-block" title={app.job.match_details?.reason}>{Math.round(app.job.match_score)}</span>}
                    <select
                      value={status}
                      onChange={e => handleStatusChange(app.id, e.target.value)}
                      className="w-full mt-2 text-xs border border-slate-200 rounded-lg px-1.5 py-1 focus:outline-none focus:ring-1 focus:ring-brand-500 bg-white">
                      {STATUSES.map(s => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
                    </select>
                    <div className="flex gap-1 mt-2">
                      <a href={app.job?.apply_url} target="_blank" rel="noopener noreferrer" className="flex-1 text-center text-xs bg-brand-600 text-white py-1 rounded-lg hover:bg-brand-700 transition-colors">Apply</a>
                      <button onClick={() => handleDelete(app.id)} className="text-xs text-red-400 hover:text-red-600 px-1.5">🗑</button>
                    </div>
                    {status === "interview" && (
                      <button onClick={() => setShowAddInterview(app.id)} className="w-full mt-1 text-xs border border-purple-200 text-purple-600 py-1 rounded-lg hover:bg-purple-50 transition-colors">+ Log Interview</button>
                    )}
                    {app.interviews?.length > 0 && (
                      <div className="mt-2 pt-2 border-t border-slate-100">
                        {app.interviews.map((iv,i) => (
                          <p key={i} className="text-xs text-slate-400">Round {iv.round} · {iv.format} · {iv.scheduled_at ? formatDate(iv.scheduled_at) : "TBD"}</p>
                        ))}
                      </div>
                    )}
                    {/* Notes */}
                    <textarea
                      value={editNotes[app.id] ?? app.notes ?? ""}
                      onChange={e => setEditNotes(prev => ({ ...prev, [app.id]: e.target.value }))}
                      placeholder="Notes…"
                      rows={2}
                      className="w-full mt-2 text-xs border border-slate-200 rounded-lg p-1.5 resize-none focus:outline-none focus:ring-1 focus:ring-brand-500"
                    />
                    {editNotes[app.id] !== undefined && editNotes[app.id] !== app.notes && (
                      <button onClick={() => handleSaveNotes(app.id)} className="w-full text-xs bg-slate-100 hover:bg-slate-200 rounded-lg py-1 mt-1 transition-colors">Save Notes</button>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}

        {/* TABLE */}
        {activeTab === "table" && applications.length > 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr>
                  {["Job Title","Company","Salary","Match","Status","Applied","Interviews","Actions"].map(h => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-bold text-slate-500 uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {applications.map((app, i) => (
                  <tr key={app.id} className={cn("border-b border-slate-100 hover:bg-slate-50 transition-colors", i === applications.length-1 && "border-b-0")}>
                    <td className="px-4 py-3 font-medium text-slate-900 max-w-40 truncate">{app.job?.title}</td>
                    <td className="px-4 py-3 text-slate-500 max-w-32 truncate">{app.job?.company}</td>
                    <td className="px-4 py-3 text-slate-500 text-xs">{formatSalary(app.job?.salary_min, app.job?.salary_max)}</td>
                    <td className="px-4 py-3"><span className="font-bold text-green-700 bg-green-50 px-2 py-0.5 rounded-full text-xs" title={app.job?.match_details?.reason}>{app.job?.match_score != null ? Math.round(app.job.match_score) : "—"}</span></td>
                    <td className="px-4 py-3">
                      <select value={app.status} onChange={e => handleStatusChange(app.id, e.target.value)}
                        className={cn("text-xs font-medium px-2.5 py-1 rounded-full border-0 focus:outline-none focus:ring-2 focus:ring-brand-500 cursor-pointer", statusColor(app.status))}>
                        {STATUSES.map(s => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
                      </select>
                    </td>
                    <td className="px-4 py-3 text-slate-400 text-xs">{app.applied_at ? formatDate(app.applied_at) : "—"}</td>
                    <td className="px-4 py-3 text-center text-xs text-slate-500">{app.interviews?.length || 0}</td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <a href={app.job?.apply_url} target="_blank" rel="noopener noreferrer" className="text-xs text-brand-600 hover:underline font-medium">Apply →</a>
                        <button onClick={() => handleDelete(app.id)} className="text-xs text-red-400 hover:text-red-600">Delete</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Add Interview Modal */}
        {showAddInterview && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-2xl">
              <h3 className="font-bold text-slate-900 text-lg mb-4">📅 Log Interview</h3>
              <div className="space-y-3">
                <input type="datetime-local" value={interview.scheduled_at} onChange={e => setInterview(p=>({...p,scheduled_at:e.target.value}))} className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
                <select value={interview.format} onChange={e => setInterview(p=>({...p,format:e.target.value}))} className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500">
                  {["video","phone","onsite","async"].map(f => <option key={f} value={f}>{f.charAt(0).toUpperCase()+f.slice(1)}</option>)}
                </select>
                <input type="number" min={1} max={5} value={interview.round} onChange={e => setInterview(p=>({...p,round:parseInt(e.target.value)}))} placeholder="Round number" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
                <input value={interview.location_or_link} onChange={e => setInterview(p=>({...p,location_or_link:e.target.value}))} placeholder="Zoom link or location" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
                <input value={interview.interviewer} onChange={e => setInterview(p=>({...p,interviewer:e.target.value}))} placeholder="Interviewer name" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
              </div>
              <div className="flex gap-3 mt-5">
                <button onClick={() => handleAddInterview(showAddInterview)} className="flex-1 bg-brand-600 hover:bg-brand-700 text-white font-medium py-2.5 rounded-xl text-sm transition-colors">Log Interview</button>
                <button onClick={() => setShowAddInterview(null)} className="flex-1 border border-slate-200 text-slate-600 font-medium py-2.5 rounded-xl text-sm hover:bg-slate-50 transition-colors">Cancel</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
