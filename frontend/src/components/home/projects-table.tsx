"use client";

import React from "react";
import { Archive, Trash2 } from "lucide-react";
import { useT } from "@/hooks/use-t";
import { formatDateRange } from "@/lib/date-utils";
import type { Project } from "@/types/planx";

export type ProjectSortMode = "last_opened" | "updated" | "name";

interface ProjectsTableProps {
  projects: Project[];
  isLoading: boolean;
  sortBy: ProjectSortMode;
  onSortChange: (next: ProjectSortMode) => void;
  onOpenProject: (project: Project) => void;
  onCreateProject: () => void;
  onToggleArchive: (project: Project) => void;
  onDeleteProject: (project: Project) => void;
}

/**
 * Sortable table list of Projects with timeline range, node completion stats, archive and delete actions.
 *
 * @param props Project list, loading flag, sort controls, and row action callbacks.
 */
export function ProjectsTable({
  projects,
  isLoading,
  sortBy,
  onSortChange,
  onOpenProject,
  onCreateProject,
  onToggleArchive,
  onDeleteProject,
}: ProjectsTableProps) {
  const t = useT();

  return (
    <section className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-semibold text-zinc-500">{t("projects")}</h2>
        <select
          value={sortBy}
          onChange={(e) => onSortChange(e.target.value as ProjectSortMode)}
          className="h-7 px-2.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 text-xs font-medium text-zinc-800 dark:text-zinc-200"
        >
          <option value="last_opened">{t("lastOpened")}</option>
          <option value="updated">{t("updated")}</option>
          <option value="name">{t("name")}</option>
        </select>
      </div>

      {isLoading ? (
        <div className="py-12 text-center text-xs text-zinc-400">Loading projects...</div>
      ) : projects.length === 0 ? (
        <div className="py-16 text-center rounded-xl border border-dashed border-zinc-200 dark:border-zinc-800 flex flex-col items-center gap-3">
          <p className="text-xs text-zinc-500">
            No projects yet. Create your first roadmap.
          </p>
          <button
            type="button"
            onClick={onCreateProject}
            className="h-8 px-3.5 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold"
          >
            + {t("newProject")}
          </button>
        </div>
      ) : (
        <div className="border-t border-zinc-200 dark:border-zinc-800 divide-y divide-zinc-100 dark:divide-zinc-900">
          {projects.map((project) => (
            <div
              key={project.id}
              onClick={() => onOpenProject(project)}
              className="h-14 px-2 flex items-center justify-between gap-4 hover:bg-zinc-50 dark:hover:bg-zinc-900/60 cursor-pointer rounded-md transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0 flex-1">
                <div className="w-9 h-7 rounded-md bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[10px] font-bold flex items-center justify-center shrink-0">
                  {project.name.slice(0, 2).toUpperCase()}
                </div>
                <span className="text-sm font-medium text-zinc-950 dark:text-zinc-50 truncate">
                  {project.name}
                </span>
                {project.status === "completed" && (
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                    {t("projectCompleted")}
                  </span>
                )}
              </div>

              <span className="hidden md:inline-block text-xs text-zinc-500 bg-zinc-100 dark:bg-zinc-900 px-2.5 py-1 rounded-md">
                {formatDateRange(project.start_date, project.end_date, t("unscheduled"))}
              </span>

              <span className="text-xs font-medium text-zinc-700 dark:text-zinc-300 w-24 text-right">
                {project.completed_nodes} / {project.total_nodes} nodes
              </span>

              <div
                className="flex items-center gap-1"
                onClick={(e) => e.stopPropagation()}
              >
                <button
                  type="button"
                  onClick={() => onToggleArchive(project)}
                  className="p-1.5 rounded text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100"
                  title={t("archived")}
                >
                  <Archive className="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => onDeleteProject(project)}
                  className="p-1.5 rounded text-zinc-400 hover:text-red-600"
                  title={t("delete")}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
