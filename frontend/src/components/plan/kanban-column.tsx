"use client";

import React, { useState } from "react";
import { useDroppable } from "@dnd-kit/core";
import { ArrowLeft, ArrowRight, Lock, Plus, Trash2 } from "lucide-react";
import { KanbanCard } from "@/components/plan/kanban-card";
import { useT } from "@/hooks/use-t";
import type { KanbanColumn as KanbanColumnModel, WorkItem } from "@/types/planx";

interface KanbanColumnProps {
  column: KanbanColumnModel;
  canMoveLeft: boolean;
  canMoveRight: boolean;
  selectedItemId: string | null;
  onSelectItem: (item: WorkItem) => void;
  onAddTask: (title: string) => void;
  onRename: (name: string) => void;
  onMoveColumn: (dir: -1 | 1) => void;
  onRequestDelete: () => void;
}

/**
 * Droppable Kanban column with inline rename, move/delete controls, card list, and quick-add task form.
 *
 * @param props Column model, reorder permissions, selection state, and mutation callbacks.
 */
export function KanbanColumn({
  column,
  canMoveLeft,
  canMoveRight,
  selectedItemId,
  onSelectItem,
  onAddTask,
  onRename,
  onMoveColumn,
  onRequestDelete,
}: KanbanColumnProps) {
  const t = useT();
  const { setNodeRef, isOver } = useDroppable({ id: column.id });
  const [adding, setAdding] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const isLocked = column.system_role === "backlog" || column.system_role === "done";

  return (
    <div
      ref={setNodeRef}
      className={`w-64 shrink-0 rounded-xl border p-2.5 flex flex-col gap-2.5 max-h-full transition-colors ${
        isOver
          ? "bg-zinc-200/70 dark:bg-zinc-800/80 border-zinc-900 dark:border-zinc-200"
          : "bg-zinc-100/80 dark:bg-zinc-900/60 border-zinc-200 dark:border-zinc-800"
      }`}
    >
      <div className="flex items-center justify-between gap-1 px-1">
        <div className="flex items-center gap-1.5 min-w-0">
          <input
            type="text"
            defaultValue={column.name}
            key={column.id + column.name}
            onBlur={(e) => {
              const v = e.target.value.trim();
              if (v && v !== column.name) onRename(v);
            }}
            className="text-xs font-bold text-zinc-950 dark:text-zinc-50 bg-transparent w-32 truncate focus:outline-none focus:border-b focus:border-zinc-400"
          />
          <span className="text-[11px] font-semibold text-zinc-500">
            {column.work_items.length}
          </span>
        </div>

        <div className="flex items-center gap-0.5">
          {isLocked ? (
            <Lock className="w-3 h-3 text-zinc-400" />
          ) : (
            <>
              {canMoveLeft && (
                <button
                  type="button"
                  onClick={() => onMoveColumn(-1)}
                  className="p-1 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
                  title="Move left"
                >
                  <ArrowLeft className="w-3 h-3" />
                </button>
              )}
              {canMoveRight && (
                <button
                  type="button"
                  onClick={() => onMoveColumn(1)}
                  className="p-1 text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
                  title="Move right"
                >
                  <ArrowRight className="w-3 h-3" />
                </button>
              )}
              <button
                type="button"
                onClick={onRequestDelete}
                className="p-1 text-zinc-400 hover:text-red-600"
                title="Delete column"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto flex flex-col gap-2 pr-0.5">
        {column.work_items.map((item) => (
          <KanbanCard
            key={item.id}
            item={item}
            selected={selectedItemId === item.id}
            onSelect={() => onSelectItem(item)}
          />
        ))}
      </div>

      {adding ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!newTitle.trim()) return;
            onAddTask(newTitle.trim());
            setNewTitle("");
            setAdding(false);
          }}
          className="flex flex-col gap-1.5"
        >
          <input
            type="text"
            autoFocus
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Task title..."
            className="h-8 px-2.5 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950 text-xs"
          />
          <div className="flex items-center gap-1.5">
            <button
              type="submit"
              className="flex-1 h-7 rounded-md bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[11px] font-semibold"
            >
              {t("create")}
            </button>
            <button
              type="button"
              onClick={() => setAdding(false)}
              className="h-7 px-2 rounded-md border border-zinc-200 dark:border-zinc-800 text-[11px] text-zinc-500"
            >
              {t("cancel")}
            </button>
          </div>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setAdding(true)}
          className="h-8 rounded-lg border border-dashed border-zinc-300 dark:border-zinc-700 text-xs text-zinc-500 hover:text-zinc-950 dark:hover:text-zinc-50 hover:border-zinc-500 flex items-center justify-center gap-1"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>{t("addTask")}</span>
        </button>
      )}
    </div>
  );
}
