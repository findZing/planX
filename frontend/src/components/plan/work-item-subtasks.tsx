"use client";

import React, { useState } from "react";
import { CheckSquare, Plus, Square, X } from "lucide-react";
import { useT } from "@/hooks/use-t";
import type { Subtask } from "@/types/planx";

interface WorkItemSubtasksProps {
  subtasks: Subtask[];
  onAdd: (title: string) => void;
  onToggle: (subtaskId: string, nextCompleted: boolean) => void;
  onDelete: (subtaskId: string) => void;
}

/**
 * Checklist subtasks section inside WorkItemInspector with inline quick-add input.
 *
 * @param props Subtasks array and CRUD callbacks.
 */
export function WorkItemSubtasks({
  subtasks,
  onAdd,
  onToggle,
  onDelete,
}: WorkItemSubtasksProps) {
  const t = useT();
  const [newSubtask, setNewSubtask] = useState("");
  const completedCount = subtasks.filter((s) => s.is_completed).length;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubtask.trim()) return;
    onAdd(newSubtask.trim());
    setNewSubtask("");
  };

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold text-zinc-500">{t("subtasks")}</span>
        <span className="text-[11px] font-semibold text-zinc-900 dark:text-zinc-100">
          {completedCount}/{subtasks.length}
        </span>
      </div>
      <div className="flex flex-col gap-1">
        {subtasks.map((st) => (
          <div
            key={st.id}
            className="flex items-center justify-between gap-2 group py-0.5"
          >
            <button
              type="button"
              onClick={() => onToggle(st.id, !st.is_completed)}
              className="flex items-center gap-2 text-left text-xs text-zinc-800 dark:text-zinc-200 min-w-0"
            >
              {st.is_completed ? (
                <CheckSquare className="w-3.5 h-3.5 text-zinc-950 dark:text-zinc-50 shrink-0" />
              ) : (
                <Square className="w-3.5 h-3.5 text-zinc-400 shrink-0" />
              )}
              <span
                className={
                  st.is_completed ? "line-through text-zinc-400 truncate" : "truncate"
                }
              >
                {st.title}
              </span>
            </button>
            <button
              type="button"
              onClick={() => onDelete(st.id)}
              className="opacity-0 group-hover:opacity-100 text-zinc-400 hover:text-red-600"
              aria-label={`Delete subtask ${st.title}`}
            >
              <X className="w-3 h-3" />
            </button>
          </div>
        ))}
        <form onSubmit={handleSubmit} className="flex items-center gap-1.5 mt-1">
          <input
            type="text"
            value={newSubtask}
            onChange={(e) => setNewSubtask(e.target.value)}
            placeholder="Add subtask..."
            className="flex-1 h-7 px-2 rounded border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-xs focus:outline-none"
          />
          <button
            type="submit"
            className="h-7 px-2 rounded bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs"
            aria-label="Add subtask"
          >
            <Plus className="w-3 h-3" />
          </button>
        </form>
      </div>
    </div>
  );
}
