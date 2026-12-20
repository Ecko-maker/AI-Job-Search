// frontend/components/layout/Sidebar.tsx
"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn, tierLabel } from "@/lib/utils";
import { useAuthStore } from "@/lib/store";
import { EXPERIMENTAL_ENABLED } from "@/lib/features";

const allNavItems: { href: string; icon: string; label: string; badge?: string; experimental?: boolean }[] = [
  { href: "/dashboard",           icon: "🏠", label: "Dashboard"          },
  { href: "/dashboard/resume",    icon: "📄", label: "Résumé"             },
  { href: "/dashboard/jobs",      icon: "🔍", label: "Job Hunter"         },
  { href: "/dashboard/interview", icon: "🎯", label: "Interview Prep"     },
  { href: "/dashboard/research",  icon: "🏢", label: "Company Research"   },
  { href: "/dashboard/linkedin",  icon: "💼", label: "LinkedIn Optimizer", badge: "Experimental", experimental: true },
  { href: "/dashboard/salary",    icon: "💰", label: "Salary Negotiation", badge: "Experimental", experimental: true },
  { href: "/dashboard/cold-email",icon: "📧", label: "Cold Email",         badge: "Experimental", experimental: true },
  { href: "/dashboard/alerts",    icon: "🔔", label: "Job Alerts",         badge: "Experimental", experimental: true },
  { href: "/dashboard/referrals", icon: "🤝", label: "Referral Finder",    badge: "Experimental", experimental: true },
  { href: "/dashboard/tracker",   icon: "🗂️", label: "Tracker"            },
  { href: "/dashboard/analytics", icon: "📊", label: "Analytics"          },
  { href: "/dashboard/settings",  icon: "⚙️", label: "Settings"           },
];
const navItems = allNavItems.filter((i) => EXPERIMENTAL_ENABLED || !i.experimental);

export default function Sidebar() {
  const pathname = usePathname();
  const user     = useAuthStore((s) => s.user);
  const tier     = tierLabel(user?.tier ?? "free");

  return (
    <aside className="hidden lg:flex flex-col w-64 min-h-screen bg-slate-900 text-white border-r border-slate-800">
      {/* Logo */}
      <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-800">
        <span className="text-2xl">🚀</span>
        <span className="font-bold text-sm leading-tight">
          Job Search<br />
          <span className="text-slate-400 font-normal">Assistant</span>
        </span>
      </div>

      {/* Tier badge */}
      <div className="px-4 py-3 border-b border-slate-800">
        <span className={cn("text-xs font-semibold px-2.5 py-1 rounded-full", tier.bg, tier.color)}>
          {tier.label}
        </span>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-3 overflow-y-auto scrollbar-hide">
        {navItems.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 mx-2 px-3 py-2.5 rounded-lg text-sm transition-colors",
                active
                  ? "bg-brand-600 text-white font-medium"
                  : "text-slate-400 hover:text-white hover:bg-slate-800"
              )}
            >
              <span className="text-base w-5 text-center">{item.icon}</span>
              <span className="flex-1">{item.label}</span>
              {item.badge && (
                <span className="text-[10px] font-bold bg-brand-500 text-white px-1.5 py-0.5 rounded-full">
                  {item.badge}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* User */}
      {user && (
        <div className="px-4 py-4 border-t border-slate-800">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center text-sm font-bold">
              {(user.name || user.email)[0].toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">{user.name || "User"}</p>
              <p className="text-xs text-slate-400 truncate">{user.email}</p>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
