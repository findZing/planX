"use client";

import React from "react";
import { CheckCircle2, Star } from "lucide-react";
import { ProjectMiniPreview } from "@/components/home/project-mini-preview";
import { useT } from "@/hooks/use-t";
import { formatDateRange } from "@/lib/date-utils";
import type { Project } from "@/types/planx";

interface RecentProjectsGridProps {
  projects: Project[];
  onOpenProject: (project: Project) => void;
  onToggleStar: (project: Project) => void;
}

/**
 * "This Week" card grid displaying recent projects with SVG roadmap mini-previews and progress bars.
 *
 * @param props Recent project list and open/star action callbacks.
 */
export function RecentProjectsGrid({
  projects,
  onOpenProject,
  onToggleStar,
}: RecentProjectsGridProps) {
  const t = useT();

  if (projects.length === 0) return null;

  return (
    <section className="flex flex-col gap-3">
      <h2 className="text-xs font-semibold text-zinc-500">{t("thisWeek")}</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {projects.map((project) => {
          const pct =
            project.total_nodes > 0
              ? Math.round((project.completed_nodes / project.total_nodes) * 100)
              : 0;
          return (
            <div
              key={project.id}
              onClick={() => onOpenProject(project)}
              className="group cursor-pointer rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden hover:border-zinc-900 dark:hover:border-zinc-400 transition-colors flex flex-col"
            >
              <div className="h-36 bg-zinc-50 dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 p-3">
                <ProjectMiniPreview
                  nodes={project.preview_nodes}
                  edges={project.preview_edges}
                />
              </div>
              <div className="p-3.5 flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-zinc-950 dark:text-zinc-50 truncate flex items-center gap-1.5">
                    {project.name}
                    {project.status === "completed" && (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                    )}
                  </span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleStar(project);
                    }}
                    className="text-zinc-400 hover:text-zinc-950 dark:hover:text-zinc-50"
                    aria-label="Toggle star"
                  >
                    <Star
                      className={`w-3.5 h-3.5 ${
                        project.is_starred
                          ? "fill-zinc-950 text-zinc-950 dark:fill-zinc-50 dark:text-zinc-50"
                          : ""
                      }`}
                    />
                  </button>
                </div>
                <div className="flex items-center justify-between text-[11px] text-zinc-500">
                  <span>
                    {formatDateRange(
                      project.start_date,
                      project.end_date,
                      t("noDatesSet")
                    )}
                  </span>
                  <span className="font-semibold text-zinc-900 dark:text-zinc-100">
                    {project.completed_nodes}/{project.total_nodes} nodes
                  </span>
                </div>
                <div className="h-1 bg-zinc-100 dark:bg-zinc-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-zinc-950 dark:bg-zinc-50 rounded-full"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
