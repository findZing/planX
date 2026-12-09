"use client";

import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { resolveMediaUrl } from "@/services/api-client";

interface MarkdownContentProps {
  content: string;
  imageClassName?: string;
}

/**
 * Render GFM Markdown with automatic resolution of backend-relative image upload URLs.
 *
 * @param props Markdown source text and optional image class overrides.
 */
export function MarkdownContent({
  content,
  imageClassName = "max-h-48 object-contain rounded-md border border-zinc-200 dark:border-zinc-800",
}: MarkdownContentProps) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        img: ({ src, alt }) => (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={resolveMediaUrl(String(src || ""))}
            alt={alt || "attachment"}
            className={imageClassName}
          />
        ),
      }}
    >
      {content}
    </ReactMarkdown>
  );
}
