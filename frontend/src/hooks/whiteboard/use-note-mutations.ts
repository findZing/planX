"use client";

import { useMutation } from "@tanstack/react-query";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";
import type { CreateNotePayload, UpdateNotePayload } from "@/types/api-payloads";
import type { WhiteboardNote } from "@/types/planx";

interface UseNoteMutationsOptions {
  projectId: string;
  onCreated?: (note: WhiteboardNote) => void;
  onDeleted?: () => void;
  onError?: (message: string) => void;
}

/**
 * TanStack Query mutations for WhiteboardNote sticky note CRUD operations.
 *
 * @param options Project scope and lifecycle/error callbacks.
 * @returns Note create, update, and delete mutation handles.
 */
export function useNoteMutations({
  projectId,
  onCreated,
  onDeleted,
  onError,
}: UseNoteMutationsOptions) {
  const { invalidateProject } = useProjectInvalidation(projectId);

  const createNote = useMutation({
    mutationFn: (payload: CreateNotePayload) => apiClient.createNote(projectId, payload),
    onSuccess: (created) => {
      invalidateProject();
      onCreated?.(created);
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to create note")),
  });

  const updateNote = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateNotePayload }) =>
      apiClient.updateNote(id, payload),
    onSuccess: () => invalidateProject(),
    onError: (err) => onError?.(getErrorMessage(err, "Failed to update note")),
  });

  const deleteNote = useMutation({
    mutationFn: (id: string) => apiClient.deleteNote(id),
    onSuccess: () => {
      invalidateProject();
      onDeleted?.();
    },
    onError: (err) => onError?.(getErrorMessage(err, "Failed to delete note")),
  });

  return { createNote, updateNote, deleteNote };
}
