// frontend/app/dashboard/research/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { researchApi } from "@/lib/api";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

export default function ResearchPage() {
  const [company, setCompany]   = useState("");
  const [title, setTitle]       = useState("");
  const [jobDesc, setJobDesc]   = useState("");
  const [loading, setLoading]   = useState(false);
  const [report, setReport]     = useState<any>(null);
  const [activeTab, setActiveTab] = useState("overview");

  async function handleResearch() {
    if (!company.trim()) return;
    setLoading(true);
    try {
      const res = await researchApi.fullReport(company, title, jobDesc);
      setReport(res.data);
      toast.success("Research complete!");
    } catch (e:any) { toast.error(e.response?.data?.detail || "Research failed."); }
    finally { setLoading(false); }
  }

  const tabs = ["overview","culture","news","role","talking-points","risk"].map(id => ({
    id, label: { overview:"🏢 Overview", culture:"🤝 Culture", news:"📰 News", role:"🎯 Role Context", "talking-points":"💬 Talking Points", risk:"⚠️ Risk" }[id] || id
  }));

  const NEWS_COLORS: Record<string,string> = { funding:"#16a34a", layoffs:"#dc2626", acquisition:"#7c3aed", product:"#2563eb", leadership:"#d97706", controversy:"#be123c" };

  return (
    <div>
      <Header title="🏢 Company Research" subtitle="Culture, news, red flags and interview talking points" />
      <div className="p-6 max-w-5xl space-y-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-3">
          <div className="flex gap-3 flex-wrap">
            <input value={company} onChange={e=>setCompany(e.target.value)} placeholder="Company name (e.g. Stripe)" className="flex-1 min-w-40 border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            <input value={title} onChange={e=>setTitle(e.target.value)} placeholder="Role (optional)" className="w-44 border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <textarea value={jobDesc} onChange={e=>setJobDesc(e.target.value)} rows={3} placeholder="Job description (optional — for more tailored insights)…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
          <button onClick={handleResearch} disabled={!company.trim()||loading} className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
            {loading?"Researching… (30-60s)":"🔍 Research Company"}
          </button>
        </div>

        {report && (
          <>
            <div className="flex gap-1 bg-slate-100 p-1 rounded-xl overflow-x-auto">
              {tabs.map(t => (
                <button key={t.id} onClick={()=>setActiveTab(t.id)} className={cn("px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors", activeTab===t.id?"bg-white shadow text-slate-900":"text-slate-500 hover:text-slate-700")}>{t.label}</button>
              ))}
            </div>

            {/* OVERVIEW */}
            {activeTab==="overview" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
                <h2 className="text-2xl font-bold text-slate-900">{report.overview?.name || company}</h2>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                  {[["Founded",report.overview?.founded],["HQ",report.overview?.headquarters],["Size",report.overview?.size],["Stage",report.overview?.stage],["Industry",report.overview?.industry],["Glassdoor",report.overview?.glassdoor_rating ? `⭐ ${report.overview.glassdoor_rating}` : null]].filter(([,v])=>v).map(([l,v])=>(
                    <div key={l as string}><p className="text-xs text-slate-400 font-medium">{l}</p><p className="text-sm font-semibold text-slate-900 mt-0.5">{v}</p></div>
                  ))}
                </div>
                {report.overview?.mission && <div className="bg-brand-50 border border-brand-100 rounded-xl p-4"><p className="text-xs font-bold text-brand-700 mb-1">Mission</p><p className="text-sm text-slate-700">{report.overview.mission}</p></div>}
                {report.overview?.products_services?.length > 0 && <div><p className="text-xs font-bold text-slate-500 mb-2">Products & Services</p><div className="flex flex-wrap gap-1">{report.overview.products_services.map((p:string,i:number)=><span key={i} className="skill-tag">{p}</span>)}</div></div>}
                {report.overview?.notable_facts?.length > 0 && <div><p className="text-xs font-bold text-slate-500 mb-2">Notable Facts</p><ul>{report.overview.notable_facts.map((f:string,i:number)=><li key={i} className="text-sm text-slate-600">• {f}</li>)}</ul></div>}
              </div>
            )}

            {/* CULTURE */}
            {activeTab==="culture" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  {[["Sentiment",report.culture?.overall_sentiment],["Remote",report.culture?.remote_policy],["Work-Life",report.culture?.work_life_balance]].filter(([,v])=>v).map(([l,v])=>(
                    <div key={l as string} className="bg-slate-50 rounded-xl p-3"><p className="text-xs text-slate-400">{l}</p><p className="text-sm font-semibold mt-0.5">{v}</p></div>
                  ))}
                </div>
                {report.culture?.culture_keywords?.length>0 && <div><p className="text-xs font-bold text-slate-500 mb-2">Culture Keywords</p><div className="flex flex-wrap gap-1">{report.culture.culture_keywords.map((k:string,i:number)=><span key={i} className="skill-tag">{k}</span>)}</div></div>}
                <div className="grid grid-cols-2 gap-4">
                  {report.culture?.glassdoor_pros?.length>0 && <div><p className="text-xs font-bold text-green-700 mb-2">✅ What employees love</p><ul>{report.culture.glassdoor_pros.map((p:string,i:number)=><li key={i} className="text-xs text-slate-600 mb-1">• {p}</li>)}</ul></div>}
                  {report.culture?.glassdoor_cons?.length>0 && <div><p className="text-xs font-bold text-red-600 mb-2">⚠️ Common concerns</p><ul>{report.culture.glassdoor_cons.map((c:string,i:number)=><li key={i} className="text-xs text-slate-600 mb-1">• {c}</li>)}</ul></div>}
                </div>
                {report.culture?.summary && <div className="bg-slate-50 rounded-xl p-4"><p className="text-sm text-slate-700">{report.culture.summary}</p></div>}
              </div>
            )}

            {/* NEWS */}
            {activeTab==="news" && (
              <div className="space-y-3">
                {(report.recent_news||[]).length===0 ? <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center text-slate-400">No recent news found.</div> :
                  (report.recent_news||[]).map((item:any,i:number) => {
                    const color = NEWS_COLORS[item.category]||"#475569";
                    return (
                      <div key={i} className="bg-white border border-slate-200 rounded-xl p-4" style={{borderLeft:`4px solid ${color}`}}>
                        <div className="flex justify-between items-start gap-2 flex-wrap">
                          <span className="text-xs font-bold px-2 py-0.5 rounded-full" style={{background:`${color}22`,color}}>{item.category}</span>
                          <span className="text-xs text-slate-400">{item.date}</span>
                        </div>
                        <p className="font-semibold text-slate-900 text-sm mt-2">{item.headline}</p>
                        <p className="text-xs text-slate-500 mt-1">{item.summary}</p>
                        {item.relevance_to_candidate && <p className="text-xs text-brand-600 mt-2">💼 {item.relevance_to_candidate}</p>}
                      </div>
                    );
                  })}
              </div>
            )}

            {/* ROLE */}
            {activeTab==="role" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
                {[["Team Structure",report.role_context?.team_likely_structure],["Reports To",report.role_context?.reporting_to]].filter(([,v])=>v).map(([l,v])=>(
                  <div key={l as string} className="bg-slate-50 rounded-xl p-3"><p className="text-xs text-slate-400">{l}</p><p className="text-sm font-semibold mt-0.5">{v}</p></div>
                ))}
                <div className="grid grid-cols-2 gap-4">
                  {report.role_context?.green_flags_in_jd?.length>0 && <div><p className="text-xs font-bold text-green-700 mb-2">✅ Green Flags</p><ul>{report.role_context.green_flags_in_jd.map((f:string,i:number)=><li key={i} className="text-xs text-slate-600 mb-1">• {f}</li>)}</ul></div>}
                  {report.role_context?.red_flags_in_jd?.length>0 && <div><p className="text-xs font-bold text-red-600 mb-2">🚩 Red Flags</p><ul>{report.role_context.red_flags_in_jd.map((f:string,i:number)=><li key={i} className="text-xs text-slate-600 mb-1">• {f}</li>)}</ul></div>}
                </div>
              </div>
            )}

            {/* TALKING POINTS */}
            {activeTab==="talking-points" && (
              <div className="space-y-3">
                {(report.talking_points||[]).map((tp:any,i:number) => {
                  const colors: Record<string,[string,string]> = { company_knowledge:["#e0e7ff","#4338ca"], alignment:["#dcfce7","#15803d"], value_add:["#fff7ed","#c2410c"], culture:["#fce7f3","#9d174d"], ambition:["#f0f9ff","#0369a1"] };
                  const [bg,fg] = colors[tp.category]||["#f8fafc","#334155"];
                  return (
                    <div key={i} className="bg-white border border-slate-200 rounded-xl p-4">
                      <span className="text-xs font-bold px-2 py-0.5 rounded-full" style={{background:bg,color:fg}}>{tp.category?.replace(/_/g," ")}</span>
                      <p className="font-semibold text-slate-900 text-sm mt-2">{tp.point}</p>
                      {tp.when_to_use && <p className="text-xs text-slate-400 mt-1 italic">When: {tp.when_to_use}</p>}
                      {tp.example_phrasing && <p className="text-sm text-slate-700 bg-slate-50 rounded-lg p-2 mt-2">💬 &quot;{tp.example_phrasing}&quot;</p>}
                    </div>
                  );
                })}
              </div>
            )}

            {/* RISK */}
            {activeTab==="risk" && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
                {report.risk_assessment?.overall_risk && (
                  <div className={cn("inline-flex items-center gap-2 px-4 py-2 rounded-full font-bold text-sm",
                    report.risk_assessment.overall_risk==="low"?"bg-green-100 text-green-800":report.risk_assessment.overall_risk==="high"?"bg-red-100 text-red-800":"bg-amber-100 text-amber-800")}>
                    Overall Risk: {report.risk_assessment.overall_risk.toUpperCase()}
                  </div>
                )}
                {report.risk_assessment?.verdict && <p className="text-sm text-slate-700 bg-slate-50 rounded-xl p-4">{report.risk_assessment.verdict}</p>}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-xs font-bold text-red-600 mb-2">🚩 Red Flags</p>
                    {(report.risk_assessment?.red_flags||[]).map((f:any,i:number) => <div key={i} className="bg-red-50 rounded-lg p-3 mb-2"><p className="text-xs font-bold text-slate-700">{f.flag} <span className="text-red-500">({f.severity})</span></p><p className="text-xs text-slate-500 mt-0.5">{f.explanation}</p></div>)}
                  </div>
                  <div>
                    <p className="text-xs font-bold text-green-700 mb-2">✅ Green Flags</p>
                    {(report.risk_assessment?.green_flags||[]).map((f:any,i:number) => <div key={i} className="bg-green-50 rounded-lg p-3 mb-2"><p className="text-xs font-bold text-slate-700">{f.flag}</p><p className="text-xs text-slate-500 mt-0.5">{f.explanation}</p></div>)}
                  </div>
                </div>
              </div>
            )}

            <button onClick={()=>{const d=JSON.stringify(report,null,2);const a=document.createElement("a");a.href=`data:application/json,${encodeURIComponent(d)}`;a.download=`${company}_research.json`;a.click();}} className="text-sm text-brand-600 hover:underline">⬇️ Download Full Report (JSON)</button>
          </>
        )}
      </div>
    </div>
  );
}
