"use client";

import React, { useState } from "react";
import { Bot, Loader2, Trash2, User as UserIcon, UserPlus, X } from "lucide-react";
import { useAuth } from "@/components/providers/auth-provider";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useProjectMembers } from "@/hooks/project/use-project-members";
import { useT } from "@/hooks/use-t";
import type { Project, ProjectRole } from "@/types/planx";

interface ProjectMembersModalProps {
  project: Project;
  open: boolean;
  onClose: () => void;
}

const HUMAN_ROLES: ProjectRole[] = ["owner", "editor", "viewer"];
const AGENT_ROLES: ProjectRole[] = ["agent", "editor", "viewer"];

/**
 * Modal managing human and AI Agent Bot memberships and RBAC roles on a Project.
 *
 * @param props Owning Project, open state, and close handler.
 * @returns Modal dialog or null when closed.
 */
export function ProjectMembersModal({
  project,
  open,
  onClose,
}: ProjectMembersModalProps) {
  const t = useT();
  const { user: currentUser } = useAuth();

  const [identifier, setIdentifier] = useState("");
  const [role, setRole] = useState<ProjectRole>("editor");
  const [selectedBotId, setSelectedBotId] = useState("");
  const [botRole, setBotRole] = useState<ProjectRole>("agent");
  const [actionError, setActionError] = useState<string | null>(null);

  const isOwner = project.current_user_role === "owner";

  const {
    members,
    agentBots,
    isLoading,
    queryError,
    addMember,
    updateMemberRole,
    removeMember,
  } = useProjectMembers({
    projectId: project.id,
    enabled: open,
    canManage: isOwner,
    onMutated: () => {
      setIdentifier("");
      setSelectedBotId("");
      setActionError(null);
    },
    onError: setActionError,
  });

  if (!open) return null;

  const memberIds = new Set(members.map((m) => m.user_id));
  const availableBots = agentBots.filter((b) => b.is_active && !memberIds.has(b.id));
  const displayError = actionError || queryError;

  const handleAddByIdentifier = (e: React.FormEvent) => {
    e.preventDefault();
    if (!identifier.trim()) return;
    addMember.mutate({ identifier: identifier.trim(), role });
  };

  const handleAddBot = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBotId) return;
    addMember.mutate({ user_id: selectedBotId, role: botRole });
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 shadow-xl flex flex-col max-h-[85vh]">
        <div className="px-5 py-4 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
              {t("members")} · {project.name}
            </h2>
            <p className="text-[11px] text-zinc-500 mt-0.5">
              Manage people and AI Agent Bots collaborating on this project.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-md flex items-center justify-center text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 hover:bg-zinc-100 dark:hover:bg-zinc-800"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto flex flex-col gap-4">
          <ErrorBanner message={displayError} onDismiss={() => setActionError(null)} />

          {isOwner && (
            <div className="flex flex-col gap-3 p-3.5 rounded-xl bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800">
              <form onSubmit={handleAddByIdentifier} className="flex items-center gap-2">
                <input
                  type="text"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="Username or Gmail (e.g. alice@gmail.com)"
                  className="flex-1 h-8 px-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
                />
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as ProjectRole)}
                  className="h-8 px-2 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs capitalize"
                >
                  {HUMAN_ROLES.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
                <button
                  type="submit"
                  disabled={!identifier.trim() || addMember.isPending}
                  className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40"
                >
                  {addMember.isPending ? (
                    <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
                  ) : (
                    <UserPlus className="w-3.5 h-3.5" />
                  )}
                  <span>Add</span>
                </button>
              </form>

              {availableBots.length > 0 && (
                <form
                  onSubmit={handleAddBot}
                  className="flex items-center gap-2 pt-2 border-t border-zinc-200 dark:border-zinc-800"
                >
                  <select
                    value={selectedBotId}
                    onChange={(e) => setSelectedBotId(e.target.value)}
                    className="flex-1 h-8 px-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs"
                  >
                    <option value="">Attach your AI Agent Bot...</option>
                    {availableBots.map((bot) => (
                      <option key={bot.id} value={bot.id}>
                        {bot.display_name} (@{bot.username})
                      </option>
                    ))}
                  </select>
                  <select
                    value={botRole}
                    onChange={(e) => setBotRole(e.target.value as ProjectRole)}
                    className="h-8 px-2 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs capitalize"
                  >
                    {AGENT_ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                  <button
                    type="submit"
                    disabled={!selectedBotId || addMember.isPending}
                    className="h-8 px-3 rounded-lg bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40"
                  >
                    <Bot className="w-3.5 h-3.5" />
                    <span>Attach</span>
                  </button>
                </form>
              )}
            </div>
          )}

          <div className="flex flex-col divide-y divide-zinc-100 dark:divide-zinc-800 border border-zinc-200 dark:border-zinc-800 rounded-xl overflow-hidden">
            {isLoading ? (
              <div className="py-6 text-center text-xs text-zinc-400">Loading members...</div>
            ) : members.length === 0 ? (
              <div className="py-6 text-center text-xs text-zinc-400">
                No members found on this project.
              </div>
            ) : (
              members.map((member) => {
                const isSelf = member.user_id === currentUser?.id;
                const isBot = member.user.actor_type === "agent";
                const allowedRoles = isBot ? AGENT_ROLES : HUMAN_ROLES;

                return (
                  <div
                    key={member.id}
                    className="px-3.5 py-2.5 flex items-center justify-between gap-3 bg-white dark:bg-zinc-900"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-7 h-7 rounded-md bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 flex items-center justify-center shrink-0">
                        {isBot ? (
                          <Bot className="w-3.5 h-3.5" />
                        ) : (
                          <UserIcon className="w-3.5 h-3.5" />
                        )}
                      </div>
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50 truncate flex items-center gap-1.5">
                          <span>{member.user.display_name}</span>
                          {isSelf && (
                            <span className="text-[10px] px-1.5 py-0.2 rounded bg-zinc-100 dark:bg-zinc-800 text-zinc-500">
                              you
                            </span>
                          )}
                          {isBot && (
                            <span className="text-[10px] px-1.5 py-0.2 rounded bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 font-semibold">
                              bot
                            </span>
                          )}
                        </div>
                        <div className="text-[11px] text-zinc-500 truncate">
                          @{member.user.username}
                          {member.user.email ? ` · ${member.user.email}` : ""}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {isOwner ? (
                        <select
                          value={member.role}
                          onChange={(e) =>
                            updateMemberRole.mutate({
                              userId: member.user_id,
                              nextRole: e.target.value as ProjectRole,
                            })
                          }
                          className="h-7 px-2 rounded-md bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-[11px] font-medium capitalize"
                        >
                          {allowedRoles.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-[11px] font-semibold capitalize text-zinc-700 dark:text-zinc-300">
                          {member.role}
                        </span>
                      )}

                      {(isOwner || isSelf) && (
                        <button
                          type="button"
                          onClick={() => removeMember.mutate(member.user_id)}
                          disabled={removeMember.isPending}
                          className="p-1.5 rounded-md text-zinc-400 hover:text-red-600 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                          title={isSelf ? "Leave project" : "Remove member"}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
