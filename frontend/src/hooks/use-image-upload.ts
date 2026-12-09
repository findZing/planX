"use client";

import type React from "react";
import { useCallback, useState } from "react";
import { getErrorMessage } from "@/lib/error-utils";
import { apiClient } from "@/services/api-client";

interface UseImageUploadOptions {
  projectId: string;
  onUploaded: (markdown: string) => void;
  onError?: (message: string) => void;
}

/**
 * Shared image file upload and clipboard paste handler for Markdown editors and comment composers.
 *
 * @param options Project scope, upload completion callback, and optional error callback.
 * @returns Uploading state, file upload handler, and textarea clipboard paste handler.
 */
export function useImageUpload({
  projectId,
  onUploaded,
  onError,
}: UseImageUploadOptions) {
  const [uploading, setUploading] = useState(false);

  const uploadFile = useCallback(
    async (file: File) => {
      setUploading(true);
      try {
        const asset = await apiClient.uploadImage(projectId, file);
        onUploaded(asset.markdown);
      } catch (err) {
        onError?.(getErrorMessage(err, "Upload failed"));
      } finally {
        setUploading(false);
      }
    },
    [projectId, onUploaded, onError]
  );

  const handlePaste = useCallback(
    async (e: React.ClipboardEvent<HTMLTextAreaElement>) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of Array.from(items)) {
        if (item.type.startsWith("image/")) {
          e.preventDefault();
          const file = item.getAsFile();
          if (file) {
            await uploadFile(file);
          }
          return;
        }
      }
    },
    [uploadFile]
  );

  return { uploading, uploadFile, handlePaste };
}
