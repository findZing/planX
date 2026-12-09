"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { DateRangeFields } from "@/components/ui/date-range-fields";
import { ErrorBanner } from "@/components/ui/error-banner";
import { InspectorPanel } from "@/components/ui/inspector-panel";
import { MarkdownEditor } from "@/components/ui/markdown-editor";
import { useT } from "@/hooks/use-t";
import type { UpdateProjectPayload } from "@/types/api-payloads";
import type { Project } from "@/types/planx";

interface ProjectOverviewInspectorProps {
  project: Project;
  errorMsg: string | null;
  onDismissError: () => void;
  onClose: () => void;
  onUpdateProject: (payload: UpdateProjectPayload) => void;
}

/**
 * Default right-panel inspector when no canvas item is selected, showing Project status, timeline, and description.
 *
 * @param props Project summary, error state, and update callback.
 */
export function ProjectOverviewInspector({
  project,
  errorMsg,
  onDismissError,
  onClose,
  onUpdateProject,
}: ProjectOverviewInspectorProps) {
  const t = useT();
  const [descDraft, setDescDraft] = useState(project.description);

  useEffect(() => {
    setDescDraft(project.description);
  }, [project.id, project.description]);

  return (
    <InspectorPanel
      title={
        <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          Project Overview
        </span>
      }
      onClose={onClose}
    >
      <ErrorBanner message={errorMsg} onDismiss={onDismissError} />

      <div className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
        {project.name}
      </div>

      <button
        type="button"
        onClick={() =>
          onUpdateProject({
            status: project.status === "completed" ? "active" : "completed",
          })
        }
        className={`h-8 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 border ${
          project.status === "completed"
            ? "bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
            : "bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 border-transparent"
        }`}
      >
        <CheckCircle2 className="w-3.5 h-3.5" />
        <span>
          {project.status === "completed" ? t("reopenProject") : t("completeProject")}
        </span>
      </button>

      <div className="p-3 rounded-lg bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
        <span className="text-[11px] font-bold text-zinc-900 dark:text-zinc-100">
          Project Timeline (Strict)
        </span>
        <DateRangeFields
          startLabel={t("startDate")}
          endLabel={t("endDate")}
          startValue={project.start_date}
          endValue={project.end_date}
          onStartChange={(val) =>
            onUpdateProject(val ? { start_date: val } : { clear_start_date: true })
          }
          onEndChange={(val) =>
            onUpdateProject(val ? { end_date: val } : { clear_end_date: true })
          }
        />
      </div>

      <div className="flex flex-col gap-1.5">
        <label className="text-[11px] font-semibold text-zinc-500">
          {t("descriptionMd")}
        </label>
        <MarkdownEditor
          projectId={project.id}
          value={descDraft}
          onChange={setDescDraft}
          onBlurSave={(val) => onUpdateProject({ description: val })}
        />
      </div>
    </InspectorPanel>
  );
}
