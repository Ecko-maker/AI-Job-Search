// frontend/app/api/auth/[...nextauth]/route.ts
// This file handles all Auth.js routes: /api/auth/signin, /api/auth/callback, etc.
import { handlers } from "@/lib/auth";
export const { GET, POST } = handlers;
