"use client";

import React, { useCallback, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ImagePlus, Loader2, Send, Trash2, Bot, User } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { MarkdownContent } from "@/components/ui/markdown-content";
import { useImageUpload } from "@/hooks/use-image-upload";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { useT } from "@/hooks/use-t";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import type { CommentTargetType } from "@/types/planx";

interface CommentThreadProps {
  projectId: string;
  targetType: CommentTargetType;
  targetId?: string;
  targetDate?: string;
}

/**
 * Reusable Markdown + Image comment thread & composer for WhiteboardNode, WorkItem, and CalendarDay.
 *
 * @param props Scope identifiers for querying and posting comments.
 */
export function CommentThread({
  projectId,
  targetType,
  targetId,
  targetDate,
}: CommentThreadProps) {
  const t = useT();
  const queryClient = useQueryClient();
  const { invalidateProject } = useProjectInvalidation(projectId);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const threadKey = queryKeys.commentsThread(
    projectId,
    targetType,
    targetId ?? targetDate ?? ""
  );

  const { data: comments = [], isLoading } = useQuery({
    queryKey: threadKey,
    queryFn: () =>
      apiClient.listComments(projectId, {
        target_type: targetType,
        target_id: targetId,
        target_date: targetDate,
      }),
    enabled: Boolean(projectId && (targetId || targetDate)),
  });

  const postMutation = useMutation({
    mutationFn: (content: string) =>
      apiClient.createComment(projectId, {
        target_type: targetType,
        target_id: targetId ?? null,
        target_date: targetDate ?? null,
        content,
      }),
    onSuccess: () => {
      setDraft("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: threadKey });
      invalidateProject();
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to post comment")),
  });

  const deleteMutation = useMutation({
    mutationFn: (commentId: string) => apiClient.deleteComment(commentId),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: threadKey });
      invalidateProject();
    },
    onError: (err) => setError(getErrorMessage(err, "Failed to delete comment")),
  });

  const handleUploaded = useCallback((markdown: string) => {
    setError(null);
    setDraft((prev) => (prev ? `${prev}\n${markdown}` : markdown));
  }, []);

  const { uploading, uploadFile, handlePaste } = useImageUpload({
    projectId,
    onUploaded: handleUploaded,
    onError: setError,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!draft.trim()) return;
    postMutation.mutate(draft.trim());
  };

  return (
    <div className="flex flex-col gap-3 h-full">
      <div className="flex-1 overflow-y-auto flex flex-col gap-2.5 pr-0.5">
        {isLoading ? (
          <div className="text-xs text-zinc-400 py-4 text-center">Loading...</div>
        ) : comments.length === 0 ? (
          <div className="text-xs text-zinc-400 py-6 text-center border border-dashed border-zinc-200 dark:border-zinc-800 rounded-lg">
            No comments yet.
          </div>
        ) : (
          comments.map((comment) => (
            <div
              key={comment.id}
              className="p-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-900/70 flex flex-col gap-1.5 group"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  <span className="w-5 h-5 rounded-md bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 flex items-center justify-center">
                    {comment.author_type === "ai_agent" ? (
                      <Bot className="w-3 h-3" />
                    ) : (
                      <User className="w-3 h-3" />
                    )}
                  </span>
                  <span className="text-[11px] font-semibold text-zinc-900 dark:text-zinc-100">
                    {comment.author
                      ? comment.author.display_name
                      : comment.author_type === "ai_agent"
                        ? "Agent · MCP"
                        : "User"}
                  </span>
                  {comment.author_type === "ai_agent" && (
                    <span className="px-1.5 py-0.2 rounded bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[9px] font-bold uppercase tracking-wide">
                      MCP
                    </span>
                  )}
                  <span className="text-[10px] text-zinc-400">
                    {new Date(comment.created_at).toLocaleString()}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => deleteMutation.mutate(comment.id)}
                  className="opacity-0 group-hover:opacity-100 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 transition-opacity"
                  aria-label="Delete comment"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
              <div className="planx-markdown">
                <MarkdownContent
                  content={comment.content}
                  imageClassName="max-h-44 object-contain rounded-md border border-zinc-200 dark:border-zinc-800"
                />
              </div>
            </div>
          ))
        )}
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950 p-2 flex flex-col gap-2"
      >
        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <textarea
          value={draft}
          rows={2}
          onChange={(e) => setDraft(e.target.value)}
          onPaste={handlePaste}
          placeholder={t("writeComment")}
          className="w-full text-xs bg-transparent text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 focus:outline-none resize-none"
        />
        <div className="flex items-center justify-between border-t border-zinc-100 dark:border-zinc-800 pt-1.5">
          <button
            type="button"
            disabled={uploading}
            onClick={() => fileRef.current?.click()}
            className="text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100 flex items-center gap-1 text-[11px]"
          >
            {uploading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <ImagePlus className="w-3.5 h-3.5" />
            )}
            <span>{t("uploadImage")}</span>
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) {
                void uploadFile(file);
                e.target.value = "";
              }
            }}
          />
          <button
            type="submit"
            disabled={!draft.trim() || postMutation.isPending}
            className="px-2.5 py-1 rounded-md bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[11px] font-semibold flex items-center gap-1 disabled:opacity-40"
          >
            <Send className="w-3 h-3" />
            <span>{t("post")}</span>
          </button>
        </div>
      </form>
    </div>
  );
}
