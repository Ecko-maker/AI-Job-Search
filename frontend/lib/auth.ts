// frontend/lib/auth.ts
// Auth.js v5 (NextAuth) — Google + GitHub + Email/Password
import NextAuth from "next-auth";
import Google from "next-auth/providers/google";
import GitHub from "next-auth/providers/github";
import Credentials from "next-auth/providers/credentials";
import { authApi } from "@/lib/api";

export const { handlers, signIn, signOut, auth } = NextAuth({
  secret: process.env.AUTH_SECRET,

  providers: [
    Google({
      clientId:     process.env.AUTH_GOOGLE_ID!,
      clientSecret: process.env.AUTH_GOOGLE_SECRET!,
    }),

    GitHub({
      clientId:     process.env.AUTH_GITHUB_ID!,
      clientSecret: process.env.AUTH_GITHUB_SECRET!,
    }),

    Credentials({
      name: "Email & Password",
      credentials: {
        email:    { label: "Email",    type: "email" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        try {
          const res = await authApi.login(
            credentials.email as string,
            credentials.password as string,
          );
          if (res.data?.access_token) {
            return {
              id:           res.data.user.id,
              email:        res.data.user.email,
              name:         res.data.user.name,
              image:        res.data.user.avatar_url,
              accessToken:  res.data.access_token,
              tier:         res.data.user.tier,
            };
          }
          return null;
        } catch {
          return null;
        }
      },
    }),
  ],

  callbacks: {
    async signIn({ user, account, profile }) {
      // OAuth providers — sync with our backend
      if (account?.provider === "google" || account?.provider === "github") {
        try {
          const res = await authApi.oauth(
            account.provider,
            account.providerAccountId,
            user.email!,
            user.name  ?? undefined,
            user.image ?? undefined,
          );
          (user as any).accessToken = res.data.access_token;
          (user as any).tier        = res.data.user.tier;
          (user as any).backendId   = res.data.user.id;
        } catch {
          return false;
        }
      }
      return true;
    },

    async jwt({ token, user }) {
      if (user) {
        token.accessToken = (user as any).accessToken;
        token.tier        = (user as any).tier ?? "free";
        token.backendId   = (user as any).backendId ?? user.id;
      }
      return token;
    },

    async session({ session, token }) {
      session.user.id          = token.backendId as string;
      (session as any).accessToken = token.accessToken;
      (session as any).tier         = token.tier;
      return session;
    },
  },

  pages: {
    signIn:  "/auth/login",
    signOut: "/auth/login",
    error:   "/auth/login",
  },

  session: { strategy: "jwt" },
});
