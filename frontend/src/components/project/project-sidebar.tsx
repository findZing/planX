"use client";

import React from "react";
import {
  Calendar as CalendarIcon,
  CheckCircle2,
  GitBranch,
  Kanban,
  PanelLeftClose,
  PanelLeftOpen,
  Users,
} from "lucide-react";
import { useT } from "@/hooks/use-t";
import { formatDateRange } from "@/lib/date-utils";
import type { Project } from "@/types/planx";

export type WorkspaceView = "whiteboard" | "plan" | "calendar";

interface ProjectSidebarProps {
  project: Project;
  view: WorkspaceView;
  open: boolean;
  onToggleOpen: () => void;
  onSelectView: (nextView: WorkspaceView) => void;
  onToggleProjectComplete: () => void;
  onOpenMembers: () => void;
}

/**
 * Collapsible Left Sidebar for the Project Workspace displaying view navigation, progress, and completion toggle.
 *
 * @param props Project summary, active workspace view, collapse state, and callbacks.
 */
export function ProjectSidebar({
  project,
  view,
  open,
  onToggleOpen,
  onSelectView,
  onToggleProjectComplete,
  onOpenMembers,
}: ProjectSidebarProps) {
  const t = useT();

  if (!open) {
    return (
      <div className="w-10 shrink-0 bg-zinc-50 dark:bg-zinc-950 border-r border-zinc-200 dark:border-zinc-800 flex flex-col items-center py-3 gap-2">
        <button
          type="button"
          onClick={onToggleOpen}
          className="p-1.5 rounded-md text-zinc-500 hover:text-zinc-950 dark:hover:text-zinc-50"
          aria-label="Expand sidebar"
        >
          <PanelLeftOpen className="w-4 h-4" />
        </button>
      </div>
    );
  }

  const pct =
    project.total_nodes > 0
      ? Math.round((project.completed_nodes / project.total_nodes) * 100)
      : 0;

  const navItems: { id: WorkspaceView; label: string; icon: typeof GitBranch }[] = [
    { id: "whiteboard", label: t("whiteboard"), icon: GitBranch },
    { id: "plan", label: t("plan"), icon: Kanban },
    { id: "calendar", label: t("calendar"), icon: CalendarIcon },
  ];

  return (
    <aside className="w-56 shrink-0 bg-zinc-50 dark:bg-zinc-950 border-r border-zinc-200 dark:border-zinc-800 p-3 flex flex-col justify-between">
      <div className="flex flex-col gap-4">
        <div className="flex flex-col gap-2 px-1">
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm font-bold text-zinc-950 dark:text-zinc-50 truncate">
              {project.name}
            </span>
            <button
              type="button"
              onClick={onToggleOpen}
              className="text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
              aria-label="Collapse sidebar"
            >
              <PanelLeftClose className="w-4 h-4" />
            </button>
          </div>

          <div className="px-2 py-1 rounded-md bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-[11px] text-zinc-600 dark:text-zinc-400 flex items-center gap-1.5">
            <CalendarIcon className="w-3 h-3 shrink-0" />
            <span className="truncate">
              {formatDateRange(project.start_date, project.end_date, t("noDatesSet"))}
            </span>
          </div>
        </div>

        <nav className="flex flex-col gap-1">
          <span className="text-[10px] font-bold uppercase tracking-wider text-zinc-400 px-2 pb-1">
            {t("workspace")}
          </span>
          {navItems.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => onSelectView(id)}
              className={`h-9 px-2.5 rounded-lg flex items-center gap-2.5 text-xs transition-colors ${
                view === id
                  ? "bg-zinc-950 text-white dark:bg-zinc-100 dark:text-zinc-950 font-semibold"
                  : "text-zinc-600 dark:text-zinc-400 hover:bg-zinc-200/60 dark:hover:bg-zinc-900 font-medium"
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{label}</span>
            </button>
          ))}
        </nav>
      </div>

        <div className="flex flex-col gap-2.5">
        <button
          type="button"
          onClick={onOpenMembers}
          className="h-8 px-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 hover:border-zinc-400 text-xs font-semibold text-zinc-900 dark:text-zinc-100 flex items-center justify-between"
        >
          <span className="flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5" />
            <span>{t("members")}</span>
          </span>
          <span className="text-[11px] font-bold px-1.5 py-0.2 rounded bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300">
            {project.member_count || 1}
          </span>
        </button>

        {project.current_user_role === "viewer" && (
          <div className="px-2.5 py-1.5 rounded-lg bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-[11px] text-zinc-500 text-center font-medium">
            {t("viewOnly")}
          </div>
        )}

        <div className="p-3 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-semibold text-zinc-900 dark:text-zinc-100">
              {t("roadmapProgress")}
            </span>
            <span className="font-bold">{pct}%</span>
          </div>
          <div className="h-1.5 bg-zinc-100 dark:bg-zinc-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-zinc-950 dark:bg-zinc-50 rounded-full"
              style={{ width: `${pct}%` }}
            />
          </div>
          <div className="flex items-center justify-between text-[10px] text-zinc-500">
            <span>
              {project.completed_nodes}/{project.total_nodes} nodes
            </span>
            <span>
              {project.completed_tasks}/{project.total_tasks} tasks
            </span>
          </div>
        </div>

        {project.current_user_role !== "viewer" && (
          <button
            type="button"
            onClick={onToggleProjectComplete}
            className={`h-8 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 border ${
              project.status === "completed"
                ? "bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                : "bg-white dark:bg-zinc-900 text-zinc-900 dark:text-zinc-100 border-zinc-200 dark:border-zinc-800 hover:border-zinc-400"
            }`}
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>
              {project.status === "completed" ? t("reopenProject") : t("completeProject")}
            </span>
          </button>
        )}
      </div>
    </aside>
  );
}
