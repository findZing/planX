"use client";

import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/query-keys";
import { getApiBaseUrl } from "@/services/api-client";

/**
 * Subscribe to the user-scoped backend SSE stream and invalidate TanStack Query caches on mutations.
 *
 * @param enabled Whether the user is authenticated and SSE should stay connected.
 * @returns Boolean indicating whether the SSE stream is currently connected.
 */
export function useSseSync(enabled = true): boolean {
  const queryClient = useQueryClient();
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!enabled) {
      setConnected(false);
      return;
    }

    const source = new EventSource(`${getApiBaseUrl()}/api/v1/events/stream`, {
      withCredentials: true,
    });

    source.onopen = () => setConnected(true);
    source.onerror = () => setConnected(false);

    source.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data) as {
          entity?: string;
          project_id?: string | null;
        };
        if (payload.entity === "system") {
          setConnected(true);
          return;
        }
        queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
        if (payload.project_id) {
          queryClient.invalidateQueries({
            queryKey: queryKeys.whiteboard(payload.project_id),
          });
          queryClient.invalidateQueries({
            queryKey: queryKeys.calendarProject(payload.project_id),
          });
          queryClient.invalidateQueries({
            queryKey: queryKeys.commentsProject(payload.project_id),
          });
          queryClient.invalidateQueries({
            queryKey: queryKeys.projectMembers(payload.project_id),
          });
        }
        queryClient.invalidateQueries({ queryKey: queryKeys.nodePlans() });
      } catch (err) {
        console.error("Failed to process SSE event:", err);
      }
    };

    return () => {
      source.close();
      setConnected(false);
    };
  }, [enabled, queryClient]);

  return connected;
}
