"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, UserPlus } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useT } from "@/hooks/use-t";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";

/**
 * Monochrome account registration page with optional Google/Gmail OAuth 2.0 sign-up.
 */
export default function RegisterPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const t = useT();

  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data: authStatus } = useQuery({
    queryKey: queryKeys.authStatus(),
    queryFn: apiClient.getAuthStatus,
  });

  const registerMutation = useMutation({
    mutationFn: apiClient.register,
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.authMe(), session.user);
      router.replace("/");
    },
    onError: (err) => setError(getErrorMessage(err, "Registration failed")),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    registerMutation.mutate({
      username: username.trim(),
      display_name: displayName.trim(),
      email: email.trim() || null,
      password,
    });
  };

  const signupDisabled = authStatus ? !authStatus.allow_signup : false;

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
            {t("signUp")}
          </h1>
          <p className="text-xs text-zinc-500">
            {authStatus && !authStatus.is_initialized
              ? "You are creating the first Admin account for this workspace."
              : "Create your planX account to manage projects and AI Agent MCP access."}
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        {signupDisabled ? (
          <div className="p-3.5 rounded-lg bg-zinc-100 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-600 dark:text-zinc-400">
            Public registration is currently disabled by the administrator.
          </div>
        ) : (
          <>
            {authStatus?.google_oauth_enabled && (
              <>
                <a
                  href={apiClient.getGoogleAuthUrl({ next: "/", mode: "login" })}
                  className="h-9 px-3 rounded-lg bg-white dark:bg-zinc-950 border border-zinc-300 dark:border-zinc-700 hover:bg-zinc-50 dark:hover:bg-zinc-800 text-xs font-semibold text-zinc-900 dark:text-zinc-100 flex items-center justify-center gap-2 transition-colors"
                >
                  <span>{t("continueWithGoogle")}</span>
                </a>
                <div className="flex items-center gap-2.5 text-[11px] text-zinc-400">
                  <div className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
                  <span>or</span>
                  <div className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
                </div>
              </>
            )}

            <form onSubmit={handleSubmit} className="flex flex-col gap-3">
              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                  {t("username")}
                </span>
                <input
                  type="text"
                  required
                  minLength={3}
                  maxLength={64}
                  pattern="^[a-zA-Z0-9._-]+$"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="alice_dev"
                  className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
                />
              </label>

              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                  {t("displayName")}
                </span>
                <input
                  type="text"
                  required
                  maxLength={120}
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Alice Nguyen"
                  className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
                />
              </label>

              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                  {t("email")} (optional)
                </span>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="alice@gmail.com"
                  className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
                />
              </label>

              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                  {t("password")} (min 6 chars)
                </span>
                <input
                  type="password"
                  required
                  minLength={6}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-950 dark:text-zinc-50 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
                />
              </label>

              <button
                type="submit"
                disabled={registerMutation.isPending}
                className="h-9 mt-1 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center justify-center gap-2 hover:opacity-90 disabled:opacity-50"
              >
                {registerMutation.isPending ? (
                  <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
                ) : (
                  <UserPlus className="w-3.5 h-3.5" />
                )}
                <span>{t("signUp")}</span>
              </button>
            </form>
          </>
        )}

        <p className="text-center text-xs text-zinc-500">
          Already have an account?{" "}
          <Link
            href="/login"
            className="font-semibold text-zinc-950 dark:text-zinc-50 underline underline-offset-2"
          >
            {t("signIn")}
          </Link>
        </p>
      </div>
    </div>
  );
}
