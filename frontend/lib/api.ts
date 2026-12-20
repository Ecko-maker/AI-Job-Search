// frontend/lib/api.ts
// ─────────────────────────────────────────────────────────────
// Typed API client — all backend calls go through here.
// Automatically attaches JWT, handles errors, supports streaming.
// ─────────────────────────────────────────────────────────────

import axios, { AxiosInstance, AxiosRequestConfig } from "axios";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// ── Axios instance ────────────────────────────────────────────
const axiosInstance: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,
  headers: { "Content-Type": "application/json" },
});

// ── JWT interceptor ───────────────────────────────────────────
axiosInstance.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor ──────────────────────────────────────
axiosInstance.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      if (typeof window !== "undefined") {
        localStorage.removeItem("access_token");
        window.location.href = "/auth/login";
      }
    }
    return Promise.reject(err);
  }
);

// ── Types ─────────────────────────────────────────────────────

export interface User {
  id:          string;
  email:       string;
  name:        string;
  avatar_url:  string | null;
  tier:        "free" | "premium" | "own_key";
  has_own_key: boolean;
  quota:       QuotaInfo;
}

export interface QuotaInfo {
  tier: string;
  quotas: Record<string, { used: number; limit: number; remaining: number }>;
  resets_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type:   string;
  user:         User;
}

export interface Resume {
  id:            string;
  filename:      string;
  parsed_json:   ParsedResume | null;
  is_active:     boolean;
  created_at:    string;
}

// Checked tailoring — see backend/tailoring/checker.py.
export interface TailorIssue {
  kind:   "unmapped" | "number" | "date" | "skill" | "title" | "term";
  value:  string;
  detail: string;
}

export interface TailoredLine {
  index:       number;
  text:        string;     // as the LLM wrote it
  cited:       number[];   // source line ids the LLM cited
  mapped:      number[];   // source line ids the checker used
  auto_mapped: boolean;
  support:     number;
  issues:      TailorIssue[];
  status:      "approved" | "blocked";
  source_text: string[];
}

export interface TailorReport {
  lines:          TailoredLine[];
  approved_count: number;
  blocked_count:  number;
  final_text:     string;  // approved lines + original text in place of blocked ones
}

// One per scored job — see backend/matching/scoring.py MatchResult.
export interface MatchDetails {
  match_score:          number | null;  // 0-100 from LLM rerank; null if not reranked
  reason:               string;         // why this score (always present)
  embedding_similarity: number;
  embedding_rank:       number;
  llm_score:            number | null;
  matched_skills:       string[];
  missing_skills:       string[];
  method:               "embedding+llm_rerank" | "embedding_only" | "not_reranked";
  embedder:             string;
}

export interface ParsedResume {
  contact:    Record<string, string>;
  summary:    string;
  experience: Array<Record<string, any>>;
  education:  Array<Record<string, any>>;
  skills:     Record<string, string[]>;
  projects:   Array<Record<string, any>>;
}

export interface Job {
  id:             string;
  title:          string;
  company:        string;
  location:       string;
  is_remote:      boolean;
  job_type:       string;
  salary_min:     number | null;
  salary_max:     number | null;
  salary_currency:string;
  description:    string;
  apply_url:      string;
  posted_at:      string | null;
  match_score:    number | null;
  match_details:  MatchDetails | null;
  source:         string;
}

export interface Application {
  id:             string;
  status:         string;
  applied_at:     string | null;
  notes:          string;
  created_at:     string;
  updated_at:     string;
  job:            Job;
  resume:         Resume | null;
  interviews:     Interview[];
}

export interface Interview {
  id:               string;
  application_id:   string;
  scheduled_at:     string | null;
  format:           string;
  round:            number;
  location_or_link: string;
  interviewer:      string;
  outcome:          string;
  thank_you_sent:   boolean;
}


// ── Auth API ──────────────────────────────────────────────────
export const authApi = {
  signup: (email: string, password: string, name?: string) =>
    axiosInstance.post<TokenResponse>("/auth/signup", { email, password, name }),

  login: (email: string, password: string) =>
    axiosInstance.post<TokenResponse>("/auth/login", { email, password }),

  oauth: (provider: string, provider_id: string, email: string, name?: string, avatar_url?: string) =>
    axiosInstance.post<TokenResponse>("/auth/oauth", { provider, provider_id, email, name, avatar_url }),

  me: () =>
    axiosInstance.get<User>("/auth/me"),

  setClaudeKey: (claude_key: string) =>
    axiosInstance.post("/auth/set-claude-key", { claude_key }),

  removeClaudeKey: () =>
    axiosInstance.delete("/auth/remove-claude-key"),

  upgradePremium: () =>
    axiosInstance.post("/auth/upgrade-premium"),
};


// ── Resume API ────────────────────────────────────────────────
export const resumeApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return axiosInstance.post<{ resume_id: string; parsed: ParsedResume }>(
      "/resume/upload", form, { headers: { "Content-Type": "multipart/form-data" } }
    );
  },

  list: () =>
    axiosInstance.get<Resume[]>("/resume/list"),

  get: (id: string) =>
    axiosInstance.get<Resume>(`/resume/${id}`),

  rewrite: (resume_id: string, target_role = "") =>
    axiosInstance.post<TailorReport>("/resume/rewrite", { resume_id, target_role }),

  tailor: (resume_id: string, job_description: string) =>
    axiosInstance.post<TailorReport>("/resume/tailor", { resume_id, job_description }),

  coverLetter: (resume_id: string, job_description: string, company?: string, title?: string) =>
    axiosInstance.post("/resume/cover-letter", { resume_id, job_description, company, title }),

  gapAnalysis: (resume_id: string, job_description: string) =>
    axiosInstance.post("/resume/gap-analysis", { resume_id, job_description }),

  improveBullets: (bullets: string[]) =>
    axiosInstance.post<TailorReport>("/resume/improve-bullets", { bullets }),

  formatAts: (resume_id: string) =>
    axiosInstance.post("/resume/format-ats", { resume_id }),

  delete: (id: string) =>
    axiosInstance.delete(`/resume/${id}`),
};


// ── Jobs API ──────────────────────────────────────────────────
export const jobsApi = {
  search: (keywords: string, location?: string, sources?: string[]) =>
    axiosInstance.post<{ total_fetched: number; scored: number; rerank_top_k: number; jobs: Job[] }>(
      "/jobs/search", { keywords, location, include_sources: sources }
    ),

  scoreManual: (url: string, resume_id?: string) =>
    axiosInstance.post("/jobs/manual", { url, resume_id }),

  list: (min_score?: number) =>
    axiosInstance.get<Job[]>("/jobs/list", { params: { min_score } }),

  saveToTracker: (job_id: string, resume_id?: string) =>
    axiosInstance.post("/jobs/save", { job_id, resume_id }),
};


// ── Tracker API ───────────────────────────────────────────────
export const trackerApi = {
  list: () =>
    axiosInstance.get<Application[]>("/tracker/applications"),

  updateStatus: (application_id: string, status: string) =>
    axiosInstance.patch(`/tracker/applications/${application_id}/status`, { status }),

  updateNotes: (application_id: string, notes: string) =>
    axiosInstance.patch(`/tracker/applications/${application_id}/notes`, { notes }),

  delete: (application_id: string) =>
    axiosInstance.delete(`/tracker/applications/${application_id}`),

  addInterview: (data: Partial<Interview> & { application_id: string }) =>
    axiosInstance.post("/tracker/interviews", data),
};


// ── Interview API ─────────────────────────────────────────────
export const interviewApi = {
  prepPack: (job_description: string, job_title?: string, company?: string, resume_id?: string) =>
    axiosInstance.post("/interview/prep-pack", { job_description, job_title, company, resume_id }),

  questions: (job_description: string, job_title?: string, company?: string, resume_id?: string) =>
    axiosInstance.post("/interview/questions", { job_description, job_title, company, resume_id }),

  starAnswers: (questions: string[], resume_id?: string) =>
    axiosInstance.post("/interview/star-answers", { questions, resume_id }),

  mockEvaluate: (question: string, candidate_answer: string, resume_id?: string) =>
    axiosInstance.post("/interview/mock-evaluate", { question, candidate_answer, resume_id }),

  askQuestions: (job_description: string, job_title?: string, company_name?: string, interview_round?: number) =>
    axiosInstance.post("/interview/ask-questions", { job_description, job_title, company_name, interview_round }),

  thankYouLetter: (data: {
    interviewer_name: string;
    interviewer_title: string;
    company: string;
    role: string;
    topics_discussed: string;
    what_you_liked: string;
    strongest_point: string;
    resume_id?: string;
  }) => axiosInstance.post("/interview/thank-you", data),
};


// ── Research API ──────────────────────────────────────────────
export const researchApi = {
  fullReport: (company_name: string, job_title?: string, job_description?: string) =>
    axiosInstance.post("/research/full-report", { company_name, job_title, job_description }),
};


// ── Analytics API ─────────────────────────────────────────────
export const analyticsApi = {
  all: () =>
    axiosInstance.get("/analytics/all"),

  summary: () =>
    axiosInstance.get("/analytics/summary"),
};


// ── Streaming helper ──────────────────────────────────────────
export async function streamResponse(
  endpoint: string,
  body: Record<string, unknown>,
  onChunk: (chunk: string) => void,
  onDone: () => void,
  onError: (err: Error) => void,
) {
  const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;

  try {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method:  "POST",
      headers: {
        "Content-Type":  "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    if (!response.body) throw new Error("No response body");

    const reader  = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) { onDone(); break; }
      onChunk(decoder.decode(value, { stream: true }));
    }
  } catch (err) {
    onError(err instanceof Error ? err : new Error(String(err)));
  }
}

export default axiosInstance;
