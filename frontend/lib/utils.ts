// frontend/lib/utils.ts
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatSalary(min?: number | null, max?: number | null, currency = "USD"): string {
  if (!min && !max) return "Salary not listed";
  const fmt = (n: number) =>
    new Intl.NumberFormat("en-US", { style: "currency", currency, maximumFractionDigits: 0 }).format(n);
  if (min && max) return `${fmt(min)} – ${fmt(max)}`;
  if (min) return `${fmt(min)}+`;
  return `Up to ${fmt(max!)}`;
}

export function formatDate(date?: string | null): string {
  if (!date) return "";
  return new Date(date).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export function timeAgo(date: string): string {
  const diff = Date.now() - new Date(date).getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7)  return `${days}d ago`;
  if (days < 30) return `${Math.floor(days / 7)}w ago`;
  return `${Math.floor(days / 30)}mo ago`;
}

// Bands follow the rerank prompt's scale (backend/matching/scoring.py).
export function matchScoreColor(score: number): string {
  if (score >= 85) return "text-green-700";
  if (score >= 65) return "text-blue-700";
  if (score >= 40) return "text-yellow-700";
  return "text-red-600";
}

export function matchScoreBg(score: number): string {
  if (score >= 85) return "bg-green-50 border-green-200";
  if (score >= 65) return "bg-blue-50 border-blue-200";
  if (score >= 40) return "bg-yellow-50 border-yellow-200";
  return "bg-red-50 border-red-200";
}

export function tierLabel(tier: string): { label: string; color: string; bg: string } {
  switch (tier) {
    case "premium":
      return { label: "⭐ Premium", color: "text-amber-700", bg: "bg-amber-50 border-amber-200" };
    case "own_key":
      return { label: "🔑 Own Key", color: "text-purple-700", bg: "bg-purple-50 border-purple-200" };
    default:
      return { label: "🆓 Free", color: "text-green-700", bg: "bg-green-50 border-green-200" };
  }
}

export function statusColor(status: string): string {
  const map: Record<string, string> = {
    saved:     "bg-slate-100 text-slate-700",
    applied:   "bg-blue-100 text-blue-700",
    interview: "bg-purple-100 text-purple-700",
    offer:     "bg-green-100 text-green-700",
    rejected:  "bg-red-100 text-red-700",
    withdrawn: "bg-orange-100 text-orange-700",
  };
  return map[status] ?? "bg-slate-100 text-slate-700";
}

export function truncate(str: string, len = 100): string {
  return str.length > len ? str.slice(0, len) + "…" : str;
}
