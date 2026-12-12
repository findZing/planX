"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, LogIn } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useT } from "@/hooks/use-t";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";

const OAUTH_ERROR_LABELS: Record<string, string> = {
  signup_disabled: "Public registration is disabled. Contact your workspace admin.",
  oauth_domain_not_allowed: "Your Google email domain is not allowed on this workspace.",
  oauth_email_unverified: "Your Google email address must be verified.",
  oauth_state_invalid: "Google sign-in session expired. Please try again.",
  access_denied: "Google sign-in was cancelled.",
  oauth_failed: "Google sign-in failed. Please try again.",
};

function GoogleIcon() {
  return (
    <svg className="w-4 h-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.79-.07-1.55-.2-2.27H12v4.3h6.45a5.52 5.52 0 0 1-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.65z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.07 7.93-2.9l-3.87-3c-1.07.72-2.45 1.14-4.06 1.14-3.12 0-5.77-2.11-6.72-4.95H1.29v3.1A12 12 0 0 0 12 24z"
      />
      <path
        fill="#FBBC05"
        d="M5.28 14.29a7.2 7.2 0 0 1 0-4.58V6.61H1.29a12 12 0 0 0 0 10.78l3.99-3.1z"
      />
      <path
        fill="#EA4335"
        d="M12 4.76c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.29 6.61l3.99 3.1c.95-2.84 3.6-4.95 6.72-4.95z"
      />
    </svg>
  );
}

function LoginFormContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const t = useT();

  const nextPath = searchParams.get("next") || "/";
  const oauthErrorKey = searchParams.get("oauth_error");

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(
    oauthErrorKey
      ? OAUTH_ERROR_LABELS[oauthErrorKey] || `Google sign-in failed (${oauthErrorKey}).`
      : null
  );

  const { data: authStatus } = useQuery({
    queryKey: queryKeys.authStatus(),
    queryFn: apiClient.getAuthStatus,
  });

  const loginMutation = useMutation({
    mutationFn: apiClient.login,
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.authMe(), session.user);
      router.replace(nextPath.startsWith("/") ? nextPath : "/");
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to sign in")),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!identifier.trim() || !password) return;
    setError(null);
    loginMutation.mutate({ identifier: identifier.trim(), password });
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-zinc-50 dark:bg-zinc-950 px-4">
      <div className="w-full max-w-sm rounded-2xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 p-7 shadow-sm flex flex-col gap-5">
        <div className="flex flex-col gap-1.5">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 flex items-center justify-center text-sm font-bold">
              X
            </div>
            <span className="text-base font-bold tracking-tight text-zinc-950 dark:text-zinc-50">
              planX
            </span>
          </div>
          <h1 className="text-lg font-bold tracking-tight text-zinc-950 dark:text-zinc-50 mt-2">
            {t("signIn")}
          </h1>
          <p className="text-xs text-zinc-500">
            Sign in to access your roadmaps, Kanban plans, and MCP tokens.
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        {authStatus?.google_oauth_enabled && (
          <>
            <a
              href={apiClient.getGoogleAuthUrl({ next: nextPath, mode: "login" })}
              className="h-9 px-3 rounded-lg bg-white dark:bg-zinc-950 border border-zinc-300 dark:border-zinc-700 hover:bg-zinc-50 dark:hover:bg-zinc-800 text-xs font-semibold text-zinc-900 dark:text-zinc-100 flex items-center justify-center gap-2 transition-colors"
            >
              <GoogleIcon />
              <span>{t("continueWithGoogle")}</span>
            </a>

            <div className="flex items-center gap-2.5 text-[11px] text-zinc-400">
              <div className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
              <span>or</span>
              <div className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
            </div>
          </>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-3.5">
          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              {t("usernameOrEmail")}
            </span>
            <input
              type="text"
              autoComplete="username"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="tester1 or you@gmail.com"
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
            />
          </label>

          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              {t("password")}
            </span>
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
            />
          </label>

          <button
            type="submit"
            disabled={loginMutation.isPending}
            className="h-9 mt-1 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center justify-center gap-2 hover:opacity-90 disabled:opacity-50"
          >
            {loginMutation.isPending ? (
              <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
            ) : (
              <LogIn className="w-3.5 h-3.5" />
            )}
            <span>{t("signIn")}</span>
          </button>
        </form>

        {(authStatus?.allow_signup ?? true) && (
          <p className="text-center text-xs text-zinc-500">
            Don&apos;t have an account?{" "}
            <Link
              href="/register"
              className="font-semibold text-zinc-950 dark:text-zinc-50 underline underline-offset-2"
            >
              {t("signUp")}
            </Link>
          </p>
        )}
      </div>
    </div>
  );
}

/**
 * Monochrome Sign-in page supporting local credentials and optional Google/Gmail OAuth 2.0.
 */
export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-zinc-50 dark:bg-zinc-950" />}>
      <LoginFormContent />
    </Suspense>
  );
}
