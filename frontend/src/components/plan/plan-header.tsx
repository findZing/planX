"use client";

import React from "react";
import { Calendar, CheckCircle2, Plus } from "lucide-react";
import { useT } from "@/hooks/use-t";
import type { WhiteboardNode } from "@/types/planx";

interface PlanHeaderProps {
  activeNode: WhiteboardNode;
  allNodes: WhiteboardNode[];
  onSelectNode: (nodeId: string) => void;
  onAddColumn: () => void;
  onToggleComplete: () => void;
}

/**
 * Top bar of the Plan workspace displaying sibling Node switcher pills, schedule badge, and actions.
 *
 * @param props Active node, sibling nodes list, and header action callbacks.
 */
export function PlanHeader({
  activeNode,
  allNodes,
  onSelectNode,
  onAddColumn,
  onToggleComplete,
}: PlanHeaderProps) {
  const t = useT();

  return (
    <div className="bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 px-5 py-3.5 flex flex-col gap-3 shrink-0">
      <div className="flex items-center gap-2 overflow-x-auto pb-0.5">
        {allNodes.map((n) => {
          const active = n.id === activeNode.id;
          return (
            <button
              key={n.id}
              type="button"
              onClick={() => onSelectNode(n.id)}
              className={`h-7 px-3 rounded-full text-xs font-semibold shrink-0 flex items-center gap-1.5 border transition-colors ${
                active
                  ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950 border-transparent"
                  : "bg-zinc-50 dark:bg-zinc-900 text-zinc-600 dark:text-zinc-400 border-zinc-200 dark:border-zinc-800 hover:border-zinc-400"
              }`}
            >
              {n.status === "completed" && <span className="text-emerald-500">✓</span>}
              <span>{n.title}</span>
            </button>
          );
        })}
      </div>

      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-3">
          <h2 className="text-base font-bold text-zinc-950 dark:text-zinc-50">
            {activeNode.title}
          </h2>
          {(activeNode.start_date || activeNode.end_date) && (
            <span className="text-[11px] font-medium text-zinc-600 dark:text-zinc-400 bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 px-2.5 py-0.5 rounded-md flex items-center gap-1">
              <Calendar className="w-3 h-3" />
              {activeNode.start_date || "…"} – {activeNode.end_date || "…"}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onAddColumn}
            className="h-8 px-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 text-xs font-medium text-zinc-700 dark:text-zinc-300 flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>{t("addColumn")}</span>
          </button>

          <button
            type="button"
            onClick={onToggleComplete}
            className={`h-8 px-3.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${
              activeNode.is_plan_completed
                ? "bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                : "bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950"
            }`}
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>
              {activeNode.is_plan_completed ? t("reopenPlan") : t("markPlanComplete")}
            </span>
          </button>
        </div>
      </div>
    </div>
  );
}
