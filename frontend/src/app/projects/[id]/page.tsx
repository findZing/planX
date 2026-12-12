"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { PanelRightOpen } from "lucide-react";
import { CalendarWorkspace } from "@/components/calendar/calendar-workspace";
import { TopTabBar } from "@/components/layout/top-tab-bar";
import { PlanWorkspace } from "@/components/plan/plan-workspace";
import { ProjectMembersModal } from "@/components/project/project-members-modal";
import {
  ProjectSidebar,
  type WorkspaceView,
} from "@/components/project/project-sidebar";
import { ErrorBanner } from "@/components/ui/error-banner";
import { WhiteboardWorkspace } from "@/components/whiteboard/whiteboard-workspace";
import { useProjectInvalidation } from "@/hooks/use-project-invalidation";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import { useUiStore } from "@/stores/ui-store";

/**
 * Normalize the URL `view` query parameter into a valid WorkspaceView,
 * mapping legacy `?view=plan` bookmarks cleanly to `"task"`.
 *
 * @param raw Raw `view` query param value.
 * @returns Normalized WorkspaceView identifier.
 */
function resolveWorkspaceView(raw: string | null): WorkspaceView {
  if (raw === "task" || raw === "plan") return "task";
  if (raw === "calendar") return "calendar";
  return "whiteboard";
}

function ProjectWorkspaceContent() {
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();

  const projectId = params.id;
  const initialView = resolveWorkspaceView(searchParams.get("view"));
  const initialNodeId = searchParams.get("node");

  const [view, setView] = useState<WorkspaceView>(initialView);
  const [activeNodeId, setActiveNodeId] = useState<string | null>(initialNodeId);
  const [membersOpen, setMembersOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const openProjectTab = useUiStore((s) => s.openProjectTab);
  const leftSidebarOpen = useUiStore((s) => s.leftSidebarOpen);
  const toggleLeftSidebar = useUiStore((s) => s.toggleLeftSidebar);
  const rightPanelOpen = useUiStore((s) => s.rightPanelOpen);
  const toggleRightPanel = useUiStore((s) => s.toggleRightPanel);

  const { invalidateProject } = useProjectInvalidation(projectId);

  const { data: whiteboard, isLoading, error } = useQuery({
    queryKey: queryKeys.whiteboard(projectId),
    queryFn: () => apiClient.getWhiteboard(projectId),
    enabled: Boolean(projectId),
  });

  useEffect(() => {
    if (whiteboard?.project) {
      openProjectTab({ id: whiteboard.project.id, name: whiteboard.project.name });
    }
  }, [whiteboard?.project, openProjectTab]);

  const toggleProjectCompleteMut = useMutation({
    mutationFn: (completed: boolean) =>
      apiClient.updateProject(projectId, { status: completed ? "completed" : "active" }),
    onSuccess: () => {
      setActionError(null);
      invalidateProject();
    },
    onError: (err) => setActionError(getErrorMessage(err, "Failed to update project status")),
  });

  const createFirstNodeMut = useMutation({
    mutationFn: () =>
      apiClient.createNode(projectId, {
        title: "Phase 1",
        start_date: whiteboard?.project.start_date ?? null,
        end_date: whiteboard?.project.end_date ?? null,
      }),
    onSuccess: (created) => {
      setActionError(null);
      invalidateProject();
      setActiveNodeId(created.id);
      setView("task");
    },
    onError: (err) => setActionError(getErrorMessage(err, "Failed to create initial node")),
  });

  const switchView = useCallback(
    (nextView: WorkspaceView, nodeId?: string) => {
      setView(nextView);
      if (nodeId) setActiveNodeId(nodeId);
      const qs = new URLSearchParams({ view: nextView });
      if (nodeId) qs.set("node", nodeId);
      router.replace(`/projects/${projectId}?${qs.toString()}`, { scroll: false });
    },
    [projectId, router]
  );

  const handleOpenPlan = useCallback(
    (nodeId: string) => switchView("task", nodeId),
    [switchView]
  );

  if (isLoading) {
    return (
      <div className="h-screen flex flex-col bg-white dark:bg-zinc-950">
        <TopTabBar />
        <div className="flex-1 flex items-center justify-center text-xs text-zinc-400">
          Loading workspace...
        </div>
      </div>
    );
  }

  if (error || !whiteboard) {
    return (
      <div className="h-screen flex flex-col bg-white dark:bg-zinc-950">
        <TopTabBar />
        <div className="flex-1 flex flex-col items-center justify-center gap-3">
          <p className="text-sm text-red-600">
            {getErrorMessage(error, "Project not found.")}
          </p>
          <button
            type="button"
            onClick={() => router.push("/")}
            className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold"
          >
            Back to Home
          </button>
        </div>
      </div>
    );
  }

  const { project, nodes } = whiteboard;

  return (
    <div className="h-screen flex flex-col bg-white dark:bg-zinc-950 overflow-hidden">
      <TopTabBar />

      {actionError && (
        <div className="px-4 py-2 border-b border-zinc-200 dark:border-zinc-800">
          <ErrorBanner message={actionError} onDismiss={() => setActionError(null)} />
        </div>
      )}

      <div className="flex-1 flex overflow-hidden relative">
        <ProjectSidebar
          project={project}
          view={view}
          open={leftSidebarOpen}
          onToggleOpen={toggleLeftSidebar}
          onSelectView={(nextView) => switchView(nextView, activeNodeId || undefined)}
          onToggleProjectComplete={() =>
            toggleProjectCompleteMut.mutate(project.status !== "completed")
          }
          onOpenMembers={() => setMembersOpen(true)}
        />

        {view === "whiteboard" && (
          <WhiteboardWorkspace data={whiteboard} onOpenPlan={handleOpenPlan} />
        )}
        {view === "task" && (
          <PlanWorkspace
            projectId={projectId}
            nodes={nodes}
            activeNodeId={activeNodeId}
            onSelectNode={handleOpenPlan}
            onCreateFirstNode={() => createFirstNodeMut.mutate()}
          />
        )}
        {view === "calendar" && (
          <CalendarWorkspace projectId={projectId} onJumpToPlan={handleOpenPlan} />
        )}

        {!rightPanelOpen && (
          <button
            type="button"
            onClick={toggleRightPanel}
            className="fixed bottom-4 right-4 z-30 h-8 px-2.5 rounded-lg bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5 shadow-lg"
          >
            <PanelRightOpen className="w-3.5 h-3.5" />
            <span>Panel</span>
          </button>
        )}
      </div>

      <ProjectMembersModal
        project={project}
        open={membersOpen}
        onClose={() => setMembersOpen(false)}
      />
    </div>
  );
}

/**
 * 3-column Project Workspace page coordinating Left Sidebar, Main Workspace (Whiteboard / Plan / Calendar), and Right Panel.
 */
export default function ProjectWorkspacePage() {
  return (
    <Suspense fallback={<div className="h-screen bg-white dark:bg-zinc-950" />}>
      <ProjectWorkspaceContent />
    </Suspense>
  );
}
