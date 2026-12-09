"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useUiStore } from "@/stores/ui-store";
import { useSseSync } from "@/hooks/use-sse-sync";

const SseStatusContext = createContext<boolean>(false);

/**
 * Read live SSE connection state anywhere inside the app.
 *
 * @returns Whether SSE real-time synchronization is connected.
 */
export function useSseStatus(): boolean {
  return useContext(SseStatusContext);
}

function SseBridge({ children }: { children: React.ReactNode }) {
  const connected = useSseSync();
  return <SseStatusContext.Provider value={connected}>{children}</SseStatusContext.Provider>;
}

/**
 * Root client providers for TanStack Query, Monochrome Light/Dark theme sync, and SSE live sync.
 *
 * @param props.children Application subtree.
 */
export function AppProviders({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 10_000,
            retry: 1,
          },
        },
      })
  );
  const theme = useUiStore((s) => s.theme);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [theme]);

  return (
    <QueryClientProvider client={queryClient}>
      <SseBridge>{children}</SseBridge>
    </QueryClientProvider>
  );
}
