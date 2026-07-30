// frontend/app/layout.tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "@/styles/globals.css";
import { Toaster } from "sonner";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: {
    default:  "Job Search Assistant — AI-Powered Career Companion",
    template: "%s | Job Search Assistant",
  },
  description:
    "AI-powered job search: résumé intelligence, ATS-filtered job matching, interview prep, company research, salary negotiation, and more.",
  keywords: ["job search", "resume", "ATS", "interview prep", "career", "AI"],
  openGraph: {
    type:        "website",
    locale:      "en_US",
    title:       "Job Search Assistant",
    description: "AI-powered career companion",
    siteName:    "Job Search Assistant",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <body className="min-h-screen bg-background font-sans antialiased">
        {children}
        <Toaster position="top-right" richColors closeButton />
      </body>
    </html>
  );
}
