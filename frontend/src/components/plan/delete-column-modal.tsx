"use client";

import React from "react";
import { ModalDialog } from "@/components/ui/modal-dialog";
import { useT } from "@/hooks/use-t";
import type { KanbanColumn } from "@/types/planx";

interface DeleteColumnModalProps {
  column: KanbanColumn | null;
  availableColumns: KanbanColumn[];
  targetColumnId: string;
  onChangeTarget: (columnId: string) => void;
  onClose: () => void;
  onConfirm: () => void;
}

/**
 * Confirmation dialog for migrating existing tasks before deleting a non-empty custom column.
 *
 * @param props Target column to delete, destination options, and confirm/close callbacks.
 */
export function DeleteColumnModal({
  column,
  availableColumns,
  targetColumnId,
  onChangeTarget,
  onClose,
  onConfirm,
}: DeleteColumnModalProps) {
  const t = useT();

  return (
    <ModalDialog
      open={Boolean(column)}
      title={t("deleteColumnTitle")}
      onClose={onClose}
      maxWidthClassName="max-w-sm"
    >
      {column && (
        <div className="p-5 flex flex-col gap-4">
          <p className="text-xs text-zinc-500">
            Column &ldquo;{column.name}&rdquo; has {column.work_items.length} task(s).
            Choose where to move them before deleting:
          </p>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-semibold text-zinc-600 dark:text-zinc-400">
              {t("selectTargetColumn")}
            </label>
            <select
              value={targetColumnId}
              onChange={(e) => onChangeTarget(e.target.value)}
              className="h-9 px-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-xs"
            >
              {availableColumns
                .filter((c) => c.id !== column.id)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="h-8 px-3 rounded-lg border border-zinc-200 dark:border-zinc-800 text-xs font-medium"
            >
              {t("cancel")}
            </button>
            <button
              type="button"
              disabled={!targetColumnId}
              onClick={onConfirm}
              className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs font-semibold disabled:opacity-40"
            >
              Move &amp; Delete
            </button>
          </div>
        </div>
      )}
    </ModalDialog>
  );
}
