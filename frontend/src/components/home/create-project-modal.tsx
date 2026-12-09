"use client";

import React, { useState } from "react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { ModalDialog } from "@/components/ui/modal-dialog";
import { useT } from "@/hooks/use-t";
import { getErrorMessage } from "@/lib/error-utils";

interface CreateProjectModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (payload: {
    name: string;
    description: string;
    start_date: string | null;
    end_date: string | null;
  }) => Promise<void>;
}

/**
 * Monochrome modal dialog to create a new Project with optional overall timeline dates.
 *
 * @param props Open state, close handler, and async submit handler.
 */
export function CreateProjectModal({
  open,
  onClose,
  onSubmit,
}: CreateProjectModalProps) {
  const t = useT();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    if (startDate && endDate && startDate > endDate) {
      setError("Start date cannot be after end date.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        name: name.trim(),
        description: description.trim(),
        start_date: startDate || null,
        end_date: endDate || null,
      });
      setName("");
      setDescription("");
      setStartDate("");
      setEndDate("");
      onClose();
    } catch (err) {
      setError(getErrorMessage(err, "Failed to create project"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModalDialog open={open} title={t("newProject")} onClose={onClose}>
      <form onSubmit={handleSubmit} className="p-5 flex flex-col gap-4">
        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
            {t("name")} *
          </label>
          <input
            type="text"
            required
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. planX MVP"
            className="h-9 px-3 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-sm text-zinc-900 dark:text-zinc-100 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-200"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
              {t("startDate")}
            </label>
            <input
              type="date"
              value={startDate}
              max={endDate || undefined}
              onChange={(e) => setStartDate(e.target.value)}
              className="h-9 px-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
              {t("endDate")}
            </label>
            <input
              type="date"
              value={endDate}
              min={startDate || undefined}
              onChange={(e) => setEndDate(e.target.value)}
              className="h-9 px-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-semibold text-zinc-700 dark:text-zinc-300">
            {t("descriptionMd")}
          </label>
          <textarea
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional overview..."
            className="p-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-xs text-zinc-900 dark:text-zinc-100 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-200"
          />
        </div>

        <div className="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="h-9 px-4 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs font-semibold text-zinc-700 dark:text-zinc-300 hover:bg-zinc-50 dark:hover:bg-zinc-900"
          >
            {t("cancel")}
          </button>
          <button
            type="submit"
            disabled={!name.trim() || submitting}
            className="h-9 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold disabled:opacity-40"
          >
            {t("create")}
          </button>
        </div>
      </form>
    </ModalDialog>
  );
}
