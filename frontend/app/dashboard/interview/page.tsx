// frontend/app/dashboard/interview/page.tsx
"use client";
import { useState } from "react";
import Header from "@/components/layout/Header";
import { interviewApi } from "@/lib/api";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

type Tab = "prep"|"questions"|"star"|"mock"|"ask"|"thankyou";

export default function InterviewPage() {
  const [tab, setTab]             = useState<Tab>("prep");
  const [loading, setLoading]     = useState(false);
  const [jobDesc, setJobDesc]     = useState("");
  const [jobTitle, setJobTitle]   = useState("");
  const [company, setCompany]     = useState("");
  const [round, setRound]         = useState(1);
  const [prepPack, setPrepPack]   = useState<any>(null);
  const [questions, setQuestions] = useState<any>(null);
  const [rawQs, setRawQs]         = useState("");
  const [starAnswers, setStarAnswers] = useState<any[]>([]);
  const [mockQ, setMockQ]         = useState("");
  const [mockA, setMockA]         = useState("");
  const [mockFeedback, setMockFeedback] = useState<any>(null);
  const [askQs, setAskQs]         = useState<any[]>([]);
  // Thank you letter state
  const [tyName, setTyName]       = useState("");
  const [tyTitle, setTyTitle]     = useState("");
  const [tyTopics, setTyTopics]   = useState("");
  const [tyLiked, setTyLiked]     = useState("");
  const [tyStrongest, setTyStrongest] = useState("");
  const [tyLetters, setTyLetters] = useState<any>(null);

  const CAT_COLORS: Record<string,string> = {
    behavioral:"#818cf8", technical:"#34d399", situational:"#fb923c",
    culture_fit:"#f472b6", role_specific:"#60a5fa",
  };
  const CAT_EMOJI: Record<string,string> = {
    behavioral:"💬", technical:"🧠", situational:"🎭", culture_fit:"🤝", role_specific:"🎯",
  };
  const DIFF_DOTS: Record<string,string> = { easy:"●", medium:"●●", hard:"●●●" };

  async function call(fn: ()=>Promise<any>, setter: (d:any)=>void) {
    setLoading(true);
    try { const r = await fn(); setter(r.data); }
    catch (e:any) { toast.error(e.response?.data?.detail || "Request failed."); }
    finally { setLoading(false); }
  }

  const tabs: { id: Tab; label: string }[] = [
    { id:"prep",     label:"📦 Prep Pack"      },
    { id:"questions",label:"❓ Questions"       },
    { id:"star",     label:"⭐ STAR Answers"    },
    { id:"mock",     label:"🎭 Mock Interview"  },
    { id:"ask",      label:"🙋 Ask Them"        },
    { id:"thankyou", label:"💌 Thank You"       },
  ];

  function renderQuestions(qs: any) {
    return Object.entries(qs || {}).map(([cat, items]: any) => {
      if (!items?.length) return null;
      const color = CAT_COLORS[cat] || "#94a3b8";
      const emoji = CAT_EMOJI[cat] || "❓";
      return (
        <div key={cat}>
          <h3 className="font-bold mt-5 mb-3" style={{ color }}>{emoji} {cat.replace(/_/g," ").replace(/\b\w/g,(c:string)=>c.toUpperCase())}</h3>
          {items.map((q:any, i:number) => (
            <div key={i} className="bg-white border border-slate-200 rounded-xl p-4 mb-3">
              <div className="flex justify-between items-start gap-3">
                <p className="font-medium text-slate-900 text-sm flex-1">{i+1}. {q.question}</p>
                <span className={cn("text-xs font-bold shrink-0", q.difficulty==="easy"?"text-green-600":q.difficulty==="hard"?"text-red-500":"text-amber-500")}>
                  {DIFF_DOTS[q.difficulty] || "●●"} {q.difficulty}
                </span>
              </div>
              {q.why_asked && <p className="text-xs text-slate-400 mt-2">💡 {q.why_asked}</p>}
            </div>
          ))}
        </div>
      );
    });
  }

  function renderStarAnswers(answers: any[]) {
    return answers.map((item:any, i:number) => (
      <details key={i} className="bg-white border border-slate-200 rounded-xl mb-3">
        <summary className="px-4 py-3 font-medium text-slate-900 text-sm cursor-pointer hover:bg-slate-50 rounded-xl">
          ❓ {item.question}
        </summary>
        <div className="px-4 pb-4 space-y-2">
          {[["Situation","situation","#6366f1"],["Task","task","#06b6d4"],["Action","action","#10b981"],["Result","result","#f59e0b"]].map(([label,key,color]) =>
            item.star_answer?.[key] ? (
              <div key={key} className="rounded-lg p-3" style={{ borderLeft:`4px solid ${color}`, background:"#f8fafc" }}>
                <p className="text-xs font-bold mb-1" style={{ color }}>{label}</p>
                <p className="text-sm text-slate-700">{item.star_answer[key]}</p>
              </div>
            ) : null
          )}
          {item.full_answer && <div className="bg-brand-50 border border-brand-100 rounded-lg p-3"><p className="text-xs font-bold text-brand-700 mb-1">Full Answer</p><p className="text-sm text-slate-700">{item.full_answer}</p></div>}
          {item.tips && <p className="text-xs text-slate-500 italic">🎓 {item.tips}</p>}
          {item.duration_seconds && <p className="text-xs text-slate-400">⏱ Target: ~{item.duration_seconds}s</p>}
        </div>
      </details>
    ));
  }

  return (
    <div>
      <Header title="🎯 Interview Preparation" subtitle="AI-powered prep tailored to your résumé and the role" />
      <div className="p-6 max-w-4xl space-y-5">

        {/* Shared inputs */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input value={company} onChange={e=>setCompany(e.target.value)} placeholder="Company name" className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            <input value={jobTitle} onChange={e=>setJobTitle(e.target.value)} placeholder="Job title" className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
          </div>
          <textarea value={jobDesc} onChange={e=>setJobDesc(e.target.value)} rows={4} placeholder="Paste job description…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
          <div className="flex items-center gap-3">
            <label className="text-sm text-slate-600 font-medium">Interview Round:</label>
            {[1,2,3,4].map(r => (
              <button key={r} onClick={()=>setRound(r)} className={cn("px-3 py-1.5 rounded-lg text-sm font-medium transition-colors", round===r?"bg-brand-600 text-white":"border border-slate-200 text-slate-600 hover:bg-slate-50")}>
                Round {r}
              </button>
            ))}
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-100 p-1 rounded-xl overflow-x-auto">
          {tabs.map(t => (
            <button key={t.id} onClick={()=>setTab(t.id)} className={cn("px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors", tab===t.id?"bg-white shadow text-slate-900":"text-slate-500 hover:text-slate-700")}>
              {t.label}
            </button>
          ))}
        </div>

        {/* PREP PACK */}
        {tab==="prep" && (
          <div className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-5">
              <h3 className="font-bold text-slate-900 mb-1">📦 Full Interview Prep Pack</h3>
              <p className="text-sm text-slate-500 mb-4">Generates questions, STAR answers, talking points and questions to ask — all at once.</p>
              <button onClick={()=>call(()=>interviewApi.prepPack(jobDesc,jobTitle,company), setPrepPack)} disabled={!jobDesc.trim()||loading}
                className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
                {loading?"Building prep pack…":"🚀 Build Full Prep Pack"}
              </button>
            </div>
            {prepPack && (
              <div className="space-y-4">
                {prepPack.talking_points?.length > 0 && (
                  <div className="bg-white border border-slate-200 rounded-2xl p-5">
                    <h3 className="font-bold text-slate-900 mb-3">💡 Key Talking Points</h3>
                    {prepPack.talking_points.map((pt:string,i:number) => <p key={i} className="text-sm text-slate-700 mb-2">• {pt}</p>)}
                  </div>
                )}
                {prepPack.questions && <div className="bg-white border border-slate-200 rounded-2xl p-5"><h3 className="font-bold text-slate-900 mb-1">❓ Interview Questions</h3>{renderQuestions(prepPack.questions)}</div>}
                {prepPack.star_answers?.length > 0 && <div className="bg-white border border-slate-200 rounded-2xl p-5"><h3 className="font-bold text-slate-900 mb-3">⭐ STAR Answers</h3>{renderStarAnswers(prepPack.star_answers)}</div>}
                {prepPack.ask_questions?.length > 0 && (
                  <div className="bg-white border border-slate-200 rounded-2xl p-5">
                    <h3 className="font-bold text-slate-900 mb-3">🙋 Questions to Ask</h3>
                    {prepPack.ask_questions.map((q:any,i:number) => (
                      <div key={i} className="border border-slate-100 rounded-xl p-3 mb-2">
                        <p className="text-sm font-medium text-slate-900">{q.question}</p>
                        {q.purpose && <p className="text-xs text-slate-400 mt-1">💡 {q.purpose}</p>}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* QUESTIONS */}
        {tab==="questions" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5">
            <button onClick={()=>call(()=>interviewApi.questions(jobDesc,jobTitle,company), d=>setQuestions(d.questions))} disabled={!jobDesc.trim()||loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading?"Generating…":"❓ Generate Questions"}
            </button>
            {questions && renderQuestions(questions)}
          </div>
        )}

        {/* STAR */}
        {tab==="star" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
            <h3 className="font-bold text-slate-900">⭐ STAR Answer Generator</h3>
            <textarea value={rawQs} onChange={e=>setRawQs(e.target.value)} rows={5} placeholder={"One question per line:\nTell me about a time you led a team under pressure.\nDescribe a difficult technical problem you solved."} className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={()=>call(()=>interviewApi.starAnswers(rawQs.split("\n").filter(Boolean).map(q=>q.trim())), d=>setStarAnswers(d.answers||[]))} disabled={!rawQs.trim()||loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading?"Writing answers…":"⭐ Generate STAR Answers"}
            </button>
            {renderStarAnswers(starAnswers)}
          </div>
        )}

        {/* MOCK */}
        {tab==="mock" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
            <h3 className="font-bold text-slate-900">🎭 Mock Interview</h3>
            <input value={mockQ} onChange={e=>setMockQ(e.target.value)} placeholder="Interview question…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            <textarea value={mockA} onChange={e=>setMockA(e.target.value)} rows={6} placeholder="Your answer (type it as you would say it)…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={()=>call(()=>interviewApi.mockEvaluate(mockQ,mockA), d=>setMockFeedback(d.feedback))} disabled={!mockQ.trim()||!mockA.trim()||loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading?"Evaluating…":"🎯 Evaluate My Answer"}
            </button>
            {mockFeedback && (
              <div className="space-y-4">
                <div className="flex items-center gap-6">
                  <div className={cn("flex items-center justify-center w-20 h-20 rounded-full border-4 text-2xl font-bold shrink-0",
                    mockFeedback.score>=85?"border-green-500 text-green-600 bg-green-50":mockFeedback.score>=70?"border-blue-500 text-blue-600 bg-blue-50":"border-red-500 text-red-600 bg-red-50")}>
                    {mockFeedback.score}
                  </div>
                  <div className="grid grid-cols-2 gap-4 flex-1">
                    <div><p className="text-xs font-bold text-green-700 mb-1">✅ Strengths</p>{mockFeedback.strengths?.map((s:string,i:number)=><p key={i} className="text-xs text-slate-600">• {s}</p>)}</div>
                    <div><p className="text-xs font-bold text-red-600 mb-1">🔧 Improvements</p>{mockFeedback.improvements?.map((s:string,i:number)=><p key={i} className="text-xs text-slate-600">• {s}</p>)}</div>
                  </div>
                </div>
                {mockFeedback.what_interviewer_thinks && <div className="bg-blue-50 border border-blue-100 rounded-xl p-4"><p className="text-xs font-bold text-blue-700 mb-1">🧑‍💼 What the interviewer thinks</p><p className="text-sm text-slate-700">{mockFeedback.what_interviewer_thinks}</p></div>}
                {mockFeedback.improved_answer && <div className="bg-green-50 border border-green-100 rounded-xl p-4"><p className="text-xs font-bold text-green-700 mb-1">✨ Improved Answer</p><p className="text-sm text-slate-700">{mockFeedback.improved_answer}</p></div>}
                {mockFeedback.follow_up_question && <div className="bg-amber-50 border border-amber-100 rounded-xl p-4"><p className="text-xs font-bold text-amber-700 mb-1">🔄 Follow-up they'd ask</p><p className="text-sm text-slate-700">{mockFeedback.follow_up_question}</p></div>}
              </div>
            )}
          </div>
        )}

        {/* ASK */}
        {tab==="ask" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
            <h3 className="font-bold text-slate-900">🙋 Questions to Ask the Interviewer</h3>
            <button onClick={()=>call(()=>interviewApi.askQuestions(jobDesc,jobTitle,company,round), d=>setAskQs(d.questions||[]))} disabled={!jobDesc.trim()||loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading?"Generating…":"🙋 Generate Questions to Ask"}
            </button>
            {askQs.map((q:any,i:number) => {
              const catColors: Record<string,[string,string]> = { role:["#e0e7ff","#4338ca"], team:["#dcfce7","#15803d"], culture:["#fce7f3","#9d174d"], growth:["#fff7ed","#c2410c"], company:["#f0f9ff","#0369a1"] };
              const [bg,fg] = catColors[q.category] || ["#f8fafc","#334155"];
              return (
                <div key={i} className="border border-slate-200 rounded-xl p-4">
                  <span className="text-xs font-bold px-2 py-0.5 rounded-full mr-2" style={{background:bg,color:fg}}>{q.category}</span>
                  <p className="text-sm font-medium text-slate-900 mt-2">{q.question}</p>
                  {q.purpose && <p className="text-xs text-slate-400 mt-1">💡 {q.purpose}</p>}
                </div>
              );
            })}
          </div>
        )}

        {/* THANK YOU */}
        {tab==="thankyou" && (
          <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-4">
            <div><h3 className="font-bold text-slate-900">💌 Thank You Letter Generator</h3><p className="text-sm text-slate-500 mt-1">Only 24% send one — but 80% of hiring managers say it matters.</p></div>
            <div className="grid grid-cols-2 gap-3">
              <input value={tyName} onChange={e=>setTyName(e.target.value)} placeholder="Interviewer name" className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
              <input value={tyTitle} onChange={e=>setTyTitle(e.target.value)} placeholder="Their title" className="border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500" />
            </div>
            <textarea value={tyTopics} onChange={e=>setTyTopics(e.target.value)} rows={2} placeholder="Key topics discussed in the interview…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <textarea value={tyLiked} onChange={e=>setTyLiked(e.target.value)} rows={2} placeholder="Something specific you liked about the company/role…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <textarea value={tyStrongest} onChange={e=>setTyStrongest(e.target.value)} rows={2} placeholder="Your strongest talking point from the interview…" className="w-full border border-slate-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 resize-none" />
            <button onClick={()=>call(()=>interviewApi.thankYouLetter({interviewer_name:tyName,interviewer_title:tyTitle,company,role:jobTitle,topics_discussed:tyTopics,what_you_liked:tyLiked,strongest_point:tyStrongest}), setTyLetters)} disabled={!tyName.trim()||loading}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium px-5 py-2.5 rounded-xl text-sm transition-colors">
              {loading?"Writing letters…":"💌 Generate Thank You Letters"}
            </button>
            {tyLetters && (
              <div className="space-y-4">
                <p className="text-xs font-bold text-slate-500 uppercase">Subject line suggestions:</p>
                {tyLetters.subject_lines?.map((s:string,i:number) => <p key={i} className="text-sm font-mono bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">{s}</p>)}
                {[["✉️ Formal","formal","border-blue-200 bg-blue-50"],["😊 Warm","warm","border-green-200 bg-green-50"],["🔄 Follow-Up (5 days)","followup","border-purple-200 bg-purple-50"]].map(([label,key,cls]) => (
                  <div key={key} className={cn("border rounded-xl p-4", cls)}>
                    <div className="flex justify-between items-center mb-2">
                      <p className="text-sm font-bold text-slate-800">{label}</p>
                      <a href={`data:text/plain,${encodeURIComponent(tyLetters[key]||"")}`} download={`thank_you_${key}.txt`} className="text-xs text-brand-600 hover:underline">⬇️ Download</a>
                    </div>
                    <p className="text-sm text-slate-700 whitespace-pre-wrap">{tyLetters[key]}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
