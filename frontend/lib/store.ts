// frontend/lib/store.ts
// Zustand global state — user, resume, jobs, applications
import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User, Resume, Job, Application } from "@/lib/api";

// ── Auth Store ────────────────────────────────────────────────
interface AuthState {
  user:         User | null;
  accessToken:  string | null;
  setUser:      (user: User | null) => void;
  setToken:     (token: string | null) => void;
  logout:       () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user:        null,
      accessToken: null,
      setUser:     (user)  => set({ user }),
      setToken:    (token) => {
        set({ accessToken: token });
        if (typeof window !== "undefined") {
          token
            ? localStorage.setItem("access_token", token)
            : localStorage.removeItem("access_token");
        }
      },
      logout: () => {
        set({ user: null, accessToken: null });
        if (typeof window !== "undefined") {
          localStorage.removeItem("access_token");
        }
      },
    }),
    {
      name:    "auth-storage",
      partialize: (state) => ({ accessToken: state.accessToken }),
    }
  )
);

// ── Resume Store ──────────────────────────────────────────────
interface ResumeState {
  resumes:       Resume[];
  activeResume:  Resume | null;
  setResumes:    (resumes: Resume[]) => void;
  setActive:     (resume: Resume | null) => void;
  addResume:     (resume: Resume) => void;
  removeResume:  (id: string) => void;
}

export const useResumeStore = create<ResumeState>()((set) => ({
  resumes:      [],
  activeResume: null,
  setResumes:   (resumes) => set({ resumes }),
  setActive:    (resume)  => set({ activeResume: resume }),
  addResume:    (resume)  => set((s) => ({
    resumes:      [resume, ...s.resumes],
    activeResume: resume,
  })),
  removeResume: (id) => set((s) => ({
    resumes:      s.resumes.filter((r) => r.id !== id),
    activeResume: s.activeResume?.id === id ? null : s.activeResume,
  })),
}));

// ── Jobs Store ────────────────────────────────────────────────
interface JobsState {
  searchResults: Job[];
  searchMeta:    { total: number; qualifying: number } | null;
  isSearching:   boolean;
  setResults:    (jobs: Job[], meta: { total: number; qualifying: number }) => void;
  setSearching:  (v: boolean) => void;
  clearResults:  () => void;
}

export const useJobsStore = create<JobsState>()((set) => ({
  searchResults: [],
  searchMeta:    null,
  isSearching:   false,
  setResults:    (jobs, meta) => set({ searchResults: jobs, searchMeta: meta, isSearching: false }),
  setSearching:  (v)          => set({ isSearching: v }),
  clearResults:  ()           => set({ searchResults: [], searchMeta: null }),
}));

// ── Tracker Store ─────────────────────────────────────────────
interface TrackerState {
  applications:     Application[];
  setApplications:  (apps: Application[]) => void;
  updateStatus:     (id: string, status: string) => void;
  removeApplication:(id: string) => void;
}

export const useTrackerStore = create<TrackerState>()((set) => ({
  applications:     [],
  setApplications:  (apps)   => set({ applications: apps }),
  updateStatus:     (id, status) => set((s) => ({
    applications: s.applications.map((a) =>
      a.id === id ? { ...a, status } : a
    ),
  })),
  removeApplication:(id) => set((s) => ({
    applications: s.applications.filter((a) => a.id !== id),
  })),
}));

// ── UI Store ──────────────────────────────────────────────────
interface UIState {
  sidebarOpen:    boolean;
  activeFeature:  string;
  setSidebarOpen: (v: boolean) => void;
  setFeature:     (f: string) => void;
}

export const useUIStore = create<UIState>()((set) => ({
  sidebarOpen:    true,
  activeFeature:  "dashboard",
  setSidebarOpen: (v) => set({ sidebarOpen: v }),
  setFeature:     (f) => set({ activeFeature: f }),
}));
