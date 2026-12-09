"use client";

import React from "react";
import { X } from "lucide-react";

interface ErrorBannerProps {
  message: string | null;
  onDismiss?: () => void;
  className?: string;
}

/**
 * Consistent inline error banner for surfacing API and validation errors in workspaces and inspectors.
 *
 * @param props Error message string and optional dismiss callback.
 */
export function ErrorBanner({ message, onDismiss, className = "" }: ErrorBannerProps) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className={`p-2 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-[11px] text-red-700 dark:text-red-300 flex items-start justify-between gap-2 ${className}`}
    >
      <span>{message}</span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-red-500 hover:text-red-700 dark:hover:text-red-200 shrink-0"
          aria-label="Dismiss error"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
}
