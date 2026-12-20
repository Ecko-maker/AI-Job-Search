// frontend/app/dashboard/(experimental)/layout.tsx
// Route group for experimental pages (URLs unchanged). When the flag is off,
// show a notice instead of a page whose backend endpoints are disabled.
import Link from "next/link";
import { EXPERIMENTAL_ENABLED } from "@/lib/features";

export default function ExperimentalLayout({ children }: { children: React.ReactNode }) {
  if (EXPERIMENTAL_ENABLED) {
    return (
      <>
        <div className="bg-amber-50 border-b border-amber-200 text-amber-800 text-xs px-6 py-2">
          🧪 Experimental: not evaluated and not covered by the tailoring checker. Review everything it writes.
        </div>
        {children}
      </>
    );
  }
  return (
    <div className="p-10 max-w-xl">
      <h1 className="text-xl font-bold text-slate-900">🧪 Experimental feature</h1>
      <p className="text-slate-600 mt-2 text-sm">
        This feature is turned off. The core of this app is job matching with a reason for every score,
        and résumé tailoring that blocks any claim not in your résumé.
      </p>
      <p className="text-slate-500 mt-2 text-xs">
        To try it, set <code>ENABLE_EXPERIMENTAL=true</code> (backend) and <code>NEXT_PUBLIC_ENABLE_EXPERIMENTAL=true</code> (frontend).
      </p>
      <Link href="/dashboard/jobs" className="inline-block mt-4 text-sm text-brand-600 hover:underline">Go to Job Hunter →</Link>
    </div>
  );
}
