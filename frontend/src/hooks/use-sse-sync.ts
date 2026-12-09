"use client";

import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/query-keys";
import { getApiBaseUrl } from "@/services/api-client";

/**
 * Subscribe to the backend SSE stream and invalidate TanStack Query caches on remote mutations.
 *
 * @returns Boolean indicating whether the SSE stream is currently connected.
 */
export function useSseSync(): boolean {
  const queryClient = useQueryClient();
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const source = new EventSource(`${getApiBaseUrl()}/api/v1/events/stream`);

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
  }, [queryClient]);

  return connected;
}
