"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, KeyRound, Link2, Loader2, Shield, Unlink } from "lucide-react";
import { useAuth } from "@/components/providers/auth-provider";
import { ErrorBanner } from "@/components/ui/error-banner";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";

/**
 * Profile, password management, and Google/Gmail OAuth account linking panel inside /settings.
 */
export function ProfileSecurityTab() {
  const { user, refreshUser } = useAuth();
  const queryClient = useQueryClient();

  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setDisplayName(user.display_name);
      setEmail(user.email || "");
    }
  }, [user]);

  const { data: authStatus, error: authStatusError } = useQuery({
    queryKey: queryKeys.authStatus(),
    queryFn: apiClient.getAuthStatus,
  });

  const updateProfileMut = useMutation({
    mutationFn: apiClient.updateProfile,
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKeys.authMe(), updated);
      setError(null);
      setNotice("Profile updated.");
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to update profile")),
  });

  const changePasswordMut = useMutation({
    mutationFn: apiClient.changePassword,
    onSuccess: () => {
      setCurrentPassword("");
      setNewPassword("");
      setError(null);
      setNotice("Password updated. Other sessions have been signed out.");
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to change password")),
  });

  const setPasswordMut = useMutation({
    mutationFn: apiClient.setPassword,
    onSuccess: async (updated) => {
      queryClient.setQueryData(queryKeys.authMe(), updated);
      await refreshUser();
      setNewPassword("");
      setError(null);
      setNotice("Local password has been set.");
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to set password")),
  });

  const unlinkGoogleMut = useMutation({
    mutationFn: apiClient.unlinkGoogle,
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKeys.authMe(), updated);
      setError(null);
      setNotice("Google account unlinked.");
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to unlink Google")),
  });

  if (!user) return null;

  const isGoogleLinked = user.linked_providers.includes("google");
  const displayError =
    error ||
    (authStatusError ? getErrorMessage(authStatusError, "Failed to load auth settings") : null);

  return (
    <div className="flex flex-col gap-6">
      <ErrorBanner message={displayError} onDismiss={() => setError(null)} />

      {notice && (
        <div className="px-3.5 py-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <Check className="w-3.5 h-3.5" />
          <span>{notice}</span>
        </div>
      )}

      <section className="p-5 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-4">
        <div>
          <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">Profile</h2>
          <p className="text-xs text-zinc-500 mt-0.5">
            Signed in as <code className="font-semibold">@{user.username}</code>
            {user.is_admin ? " · Admin" : ""}
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setNotice(null);
            updateProfileMut.mutate({
              display_name: displayName.trim(),
              email: email.trim() || null,
            });
          }}
          className="grid grid-cols-1 sm:grid-cols-2 gap-3.5"
        >
          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              Display name
            </span>
            <input
              type="text"
              required
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              Email
            </span>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@gmail.com"
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
            />
          </label>
          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={updateProfileMut.isPending}
              className="h-8 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
            >
              {updateProfileMut.isPending && (
                <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
              )}
              <span>Save profile</span>
            </button>
          </div>
        </form>
      </section>

      <section className="p-5 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-4">
        <div className="flex items-center gap-2">
          <Shield className="w-4 h-4 text-zinc-700 dark:text-zinc-300" />
          <div>
            <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
              Connected Accounts (Gmail / Google)
            </h2>
            <p className="text-xs text-zinc-500">
              Sign in with your Google account using OAuth 2.0 + PKCE.
            </p>
          </div>
        </div>

        <div className="p-3.5 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-3">
          <div>
            <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
              Google (Gmail)
            </div>
            <div className="text-[11px] text-zinc-500">
              {isGoogleLinked
                ? `Connected${user.email ? ` (${user.email})` : ""}`
                : authStatus?.google_oauth_enabled
                  ? "Not connected"
                  : "Google OAuth is not configured on this server (.env)"}
            </div>
          </div>

          {isGoogleLinked ? (
            <button
              type="button"
              onClick={() => {
                setNotice(null);
                unlinkGoogleMut.mutate();
              }}
              disabled={unlinkGoogleMut.isPending || !user.has_password}
              title={
                !user.has_password
                  ? "Set a local password first before unlinking Google"
                  : "Unlink Google account"
              }
              className="h-8 px-3 rounded-lg border border-zinc-300 dark:border-zinc-700 text-xs font-semibold text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 flex items-center gap-1.5 disabled:opacity-40"
            >
              <Unlink className="w-3.5 h-3.5" />
              <span>Unlink</span>
            </button>
          ) : authStatus?.google_oauth_enabled ? (
            <a
              href={apiClient.getGoogleAuthUrl({ next: "/settings?tab=profile", mode: "link" })}
              className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5"
            >
              <Link2 className="w-3.5 h-3.5" />
              <span>Link Google</span>
            </a>
          ) : null}
        </div>
      </section>

      <section className="p-5 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-4">
        <div className="flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-zinc-700 dark:text-zinc-300" />
          <div>
            <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
              {user.has_password ? "Change Password" : "Set Local Password"}
            </h2>
            <p className="text-xs text-zinc-500">
              {user.has_password
                ? "Rotate your password and invalidate other active browser sessions."
                : "Set a fallback password so you can also sign in with username & password."}
            </p>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setNotice(null);
            if (user.has_password) {
              changePasswordMut.mutate({
                current_password: currentPassword,
                new_password: newPassword,
              });
            } else {
              setPasswordMut.mutate({ new_password: newPassword });
            }
          }}
          className="grid grid-cols-1 sm:grid-cols-2 gap-3.5"
        >
          {user.has_password && (
            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Current password
              </span>
              <input
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
              />
            </label>
          )}
          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              New password (min 6 chars)
            </span>
            <input
              type="password"
              required
              minLength={6}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
            />
          </label>
          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={changePasswordMut.isPending || setPasswordMut.isPending}
              className="h-8 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold disabled:opacity-50"
            >
              {user.has_password ? "Update password" : "Set password"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
