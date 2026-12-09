"use client";

import React, { useCallback, useRef, useState } from "react";
import { ImagePlus, Eye, Pencil, Loader2 } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { MarkdownContent } from "@/components/ui/markdown-content";
import { useImageUpload } from "@/hooks/use-image-upload";
import { useT } from "@/hooks/use-t";

interface MarkdownEditorProps {
  projectId: string;
  value: string;
  onChange: (next: string) => void;
  onBlurSave?: (current: string) => void;
  placeholder?: string;
  minRows?: number;
  compact?: boolean;
}

/**
 * Monochrome Markdown + Image editor with live preview, file picker upload, and clipboard image paste.
 *
 * @param props Editor state, project scope for uploads, and save callbacks.
 */
export function MarkdownEditor({
  projectId,
  value,
  onChange,
  onBlurSave,
  placeholder = "Write Markdown or paste an image...",
  minRows = 4,
  compact = false,
}: MarkdownEditorProps) {
  const t = useT();
  const [mode, setMode] = useState<"edit" | "preview">(value ? "preview" : "edit");
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const handleUploaded = useCallback(
    (markdown: string) => {
      setError(null);
      const next = value ? `${value}\n\n${markdown}` : markdown;
      onChange(next);
      onBlurSave?.(next);
    },
    [value, onChange, onBlurSave]
  );

  const { uploading, uploadFile, handlePaste } = useImageUpload({
    projectId,
    onUploaded: handleUploaded,
    onError: setError,
  });

  return (
    <div className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 overflow-hidden">
      <div className="flex items-center justify-between px-2.5 py-1.5 border-b border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950">
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setMode("edit")}
            className={`px-2 py-0.5 rounded text-[11px] font-medium flex items-center gap-1 ${
              mode === "edit"
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-950"
                : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            }`}
          >
            <Pencil className="w-3 h-3" />
            <span>{t("edit")}</span>
          </button>
          <button
            type="button"
            onClick={() => setMode("preview")}
            className={`px-2 py-0.5 rounded text-[11px] font-medium flex items-center gap-1 ${
              mode === "preview"
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-950"
                : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            }`}
          >
            <Eye className="w-3 h-3" />
            <span>{t("preview")}</span>
          </button>
        </div>

        <button
          type="button"
          disabled={uploading}
          onClick={() => fileInputRef.current?.click()}
          className="text-[11px] font-medium text-zinc-700 dark:text-zinc-300 hover:text-black dark:hover:text-white flex items-center gap-1 disabled:opacity-50"
        >
          {uploading ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <ImagePlus className="w-3.5 h-3.5" />
          )}
          {!compact && <span>{t("uploadImage")}</span>}
        </button>
        <input
          ref={fileInputRef}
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
      </div>

      {error && (
        <ErrorBanner
          message={error}
          onDismiss={() => setError(null)}
          className="rounded-none border-x-0 border-t-0"
        />
      )}

      {mode === "edit" ? (
        <textarea
          value={value}
          rows={minRows}
          onChange={(e) => onChange(e.target.value)}
          onBlur={() => onBlurSave?.(value)}
          onPaste={handlePaste}
          placeholder={placeholder}
          className="w-full p-2.5 text-xs bg-transparent text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 focus:outline-none resize-y font-mono"
        />
      ) : (
        <div
          onClick={() => setMode("edit")}
          className="p-2.5 min-h-[72px] cursor-text planx-markdown"
        >
          {value.trim() ? (
            <MarkdownContent content={value} />
          ) : (
            <span className="text-xs text-zinc-400 italic">{placeholder}</span>
          )}
        </div>
      )}
    </div>
  );
}
