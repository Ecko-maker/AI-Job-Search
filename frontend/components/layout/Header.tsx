// frontend/components/layout/Header.tsx
"use client";
import { useAuthStore } from "@/lib/store";
import { tierLabel } from "@/lib/utils";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

interface HeaderProps {
  title:    string;
  subtitle?: string;
}

export default function Header({ title, subtitle }: HeaderProps) {
  const router  = useRouter();
  const user    = useAuthStore((s) => s.user);
  const logout  = useAuthStore((s) => s.logout);
  const tier    = tierLabel(user?.tier ?? "free");

  function handleLogout() {
    logout();
    toast.success("Signed out");
    router.push("/");
  }

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-slate-100 px-6 py-4 flex items-center justify-between">
      <div>
        <h1 className="text-xl font-bold text-slate-900">{title}</h1>
        {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
      </div>

      <div className="flex items-center gap-4">
        {/* Tier badge */}
        <Link href="/dashboard/settings" className={`hidden sm:flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-full border ${tier.bg} ${tier.color} hover:opacity-80 transition-opacity`}>
          {tier.label}
          {user?.tier === "free" && (
            <span className="ml-1 text-[10px] opacity-70">Upgrade →</span>
          )}
        </Link>

        {/* User menu */}
        {user && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center text-sm font-bold text-white">
              {(user.name || user.email)[0].toUpperCase()}
            </div>
            <button onClick={handleLogout} className="text-xs text-slate-400 hover:text-slate-700 transition-colors hidden sm:block">
              Sign out
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
