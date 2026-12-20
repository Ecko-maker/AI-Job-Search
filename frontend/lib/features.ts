// frontend/lib/features.ts
// Experimental features (salary, LinkedIn, cold email, referrals, alerts,
// cover letter, gap analysis) are hidden unless this is set at build time.
// Mirrors ENABLE_EXPERIMENTAL in the backend, which disables their endpoints.
export const EXPERIMENTAL_ENABLED = process.env.NEXT_PUBLIC_ENABLE_EXPERIMENTAL === "true";
