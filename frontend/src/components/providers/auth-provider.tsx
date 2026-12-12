"use client";

import React, { createContext, useCallback, useContext, useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { ApiError, apiClient } from "@/services/api-client";
import type { AuthUser } from "@/types/planx";

const PUBLIC_PATHS = new Set(["/login", "/register"]);

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  authError: string | null;
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  isLoading: true,
  isAuthenticated: false,
  authError: null,
  refreshUser: async () => {},
  logout: async () => {},
});

/**
 * Access current authentication state and session helpers anywhere in the client tree.
 *
 * @returns AuthContextValue with user profile, loading flag, error message, and logout helper.
 */
export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}

/**
 * Client-side auth provider resolving /api/v1/auth/me and protecting private routes.
 * Distinguishes unauthenticated 401 responses from unexpected network/server errors.
 *
 * @param props.children Application subtree.
 * @returns Provider wrapping the app subtree or a loading/error boundary on private routes.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const isPublic = PUBLIC_PATHS.has(pathname);

  const {
    data: user = null,
    isLoading,
    error,
    refetch,
  } = useQuery<AuthUser | null>({
    queryKey: queryKeys.authMe(),
    queryFn: async () => {
      try {
        return await apiClient.getMe();
      } catch (err: unknown) {
        if (err instanceof ApiError && err.status === 401) {
          return null;
        }
        console.error("Failed to verify authentication session:", err);
        throw err;
      }
    },
    staleTime: 60_000,
    retry: false,
  });

  const authError = error
    ? getErrorMessage(error, "Unable to reach the planX server.")
    : null;

  useEffect(() => {
    if (isLoading || authError) return;
    if (!user && !isPublic) {
      const next =
        pathname && pathname !== "/" ? `?next=${encodeURIComponent(pathname)}` : "";
      router.replace(`/login${next}`);
    } else if (user && isPublic) {
      router.replace("/");
    }
  }, [isLoading, authError, user, isPublic, pathname, router]);

  const refreshUser = useCallback(async () => {
    await refetch();
  }, [refetch]);

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
    } catch (err: unknown) {
      console.warn("Logout request failed; clearing local client session anyway:", err);
    }
    queryClient.setQueryData(queryKeys.authMe(), null);
    queryClient.clear();
    router.replace("/login");
  }, [queryClient, router]);

  const blockedPrivate = !isPublic && (isLoading || !user);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        authError,
        refreshUser,
        logout,
      }}
    >
      {!isPublic && authError ? (
        <div className="h-screen flex flex-col items-center justify-center gap-3 bg-white dark:bg-zinc-950 px-4 text-center">
          <p className="text-xs font-medium text-red-600 max-w-md">{authError}</p>
          <button
            type="button"
            onClick={() => void refetch()}
            className="h-8 px-3.5 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold"
          >
            Retry
          </button>
        </div>
      ) : blockedPrivate ? (
        <div className="h-screen flex items-center justify-center bg-white dark:bg-zinc-950 text-xs text-zinc-400">
          Loading workspace...
        </div>
      ) : (
        children
      )}
    </AuthContext.Provider>
  );
}
