"use client";

import React, { Suspense, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { CreateProjectModal } from "@/components/home/create-project-modal";
import {
  HomeSidebar,
  type ProjectFilterMode,
} from "@/components/home/home-sidebar";
import {
  ProjectsTable,
  type ProjectSortMode,
} from "@/components/home/projects-table";
import { RecentProjectsGrid } from "@/components/home/recent-projects-grid";
import { TopTabBar } from "@/components/layout/top-tab-bar";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useT } from "@/hooks/use-t";
import { getErrorMessage } from "@/lib/error-utils";
import { queryKeys } from "@/lib/query-keys";
import { apiClient } from "@/services/api-client";
import { useUiStore } from "@/stores/ui-store";
import type { UpdateProjectPayload } from "@/types/api-payloads";
import type { Project } from "@/types/planx";

function HomeContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const t = useT();
  const queryClient = useQueryClient();
  const openProjectTab = useUiStore((s) => s.openProjectTab);
  const closeProjectTab = useUiStore((s) => s.closeProjectTab);

  const [filter, setFilter] = useState<ProjectFilterMode>("all");
  const [sortBy, setSortBy] = useState<ProjectSortMode>("last_opened");
  const [search, setSearch] = useState("");
  const [createOpen, setCreateOpen] = useState(() => searchParams.get("new") === "1");
  const [actionError, setActionError] = useState<string | null>(null);

  const { data: projects = [], isLoading, error } = useQuery({
    queryKey: queryKeys.projectsList(filter, search, sortBy),
    queryFn: () =>
      apiClient.listProjects({
        starred_only: filter === "starred",
        archived_only: filter === "archived",
        search: search || undefined,
        sort_by: sortBy,
      }),
  });

  const createMutation = useMutation({
    mutationFn: apiClient.createProject,
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
      openProjectTab({ id: created.id, name: created.name });
      router.push(`/projects/${created.id}`);
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateProjectPayload }) =>
      apiClient.updateProject(id, payload),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
    },
    onError: (err) => setActionError(getErrorMessage(err, "Failed to update project")),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteProject(id),
    onSuccess: (_res, id) => {
      setActionError(null);
      closeProjectTab(id);
      queryClient.invalidateQueries({ queryKey: queryKeys.projects() });
    },
    onError: (err) => setActionError(getErrorMessage(err, "Failed to delete project")),
  });

  const recentProjects = useMemo(() => projects.slice(0, 3), [projects]);

  const handleOpenProject = (project: Project) => {
    openProjectTab({ id: project.id, name: project.name });
    router.push(`/projects/${project.id}`);
  };

  const displayError =
    actionError || (error ? getErrorMessage(error, "Failed to load projects") : null);

  return (
    <div className="h-screen flex flex-col bg-white dark:bg-zinc-950">
      <TopTabBar onQuickCreateProject={() => setCreateOpen(true)} />

      <div className="flex-1 flex overflow-hidden">
        <HomeSidebar
          search={search}
          filter={filter}
          onSearchChange={setSearch}
          onFilterChange={setFilter}
        />

        <main className="flex-1 overflow-y-auto px-8 lg:px-14 py-9">
          <div className="max-w-5xl mx-auto flex flex-col gap-8">
            <div className="flex items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold tracking-tight text-zinc-950 dark:text-zinc-50">
                  {filter === "starred"
                    ? t("starred")
                    : filter === "archived"
                      ? t("archived")
                      : t("allProjects")}
                </h1>
                <p className="text-xs text-zinc-500 mt-1">{t("homeSubtitle")}</p>
              </div>
              <button
                type="button"
                onClick={() => setCreateOpen(true)}
                className="h-9 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-2 hover:opacity-90"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>{t("newProject")}</span>
              </button>
            </div>

            <ErrorBanner
              message={displayError}
              onDismiss={() => setActionError(null)}
            />

            <RecentProjectsGrid
              projects={recentProjects}
              onOpenProject={handleOpenProject}
              onToggleStar={(project) =>
                updateMutation.mutate({
                  id: project.id,
                  payload: { is_starred: !project.is_starred },
                })
              }
            />

            <ProjectsTable
              projects={projects}
              isLoading={isLoading}
              sortBy={sortBy}
              onSortChange={setSortBy}
              onOpenProject={handleOpenProject}
              onCreateProject={() => setCreateOpen(true)}
              onToggleArchive={(project) =>
                updateMutation.mutate({
                  id: project.id,
                  payload: { is_archived: !project.is_archived },
                })
              }
              onDeleteProject={(project) => {
                if (window.confirm(`Delete project "${project.name}" permanently?`)) {
                  deleteMutation.mutate(project.id);
                }
              }}
            />
          </div>
        </main>
      </div>

      <CreateProjectModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSubmit={async (payload) => {
          await createMutation.mutateAsync(payload);
        }}
      />
    </div>
  );
}

/**
 * Home dashboard page listing planX projects with search, filtering, and creation modal.
 */
export default function HomePage() {
  return (
    <Suspense fallback={<div className="h-screen bg-white dark:bg-zinc-950" />}>
      <HomeContent />
    </Suspense>
  );
}
