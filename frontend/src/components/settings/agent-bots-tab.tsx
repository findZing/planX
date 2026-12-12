"use client";

import React, { useState } from "react";
import { Bot, Loader2, Plus, Power, Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useAgentBots } from "@/hooks/settings/use-agent-bots";

/**
 * Management panel for dedicated AI Agent Bot accounts (actor_type='agent') owned by the current user.
 *
 * @returns Settings tab UI for creating, toggling, and deleting AI Agent Bots.
 */
export function AgentBotsTab() {
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  const { bots, isLoading, queryError, createBot, toggleBotActive, deleteBot } =
    useAgentBots({
      onCreated: () => {
        setUsername("");
        setDisplayName("");
        setActionError(null);
      },
      onError: setActionError,
    });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !displayName.trim()) return;
    createBot.mutate({
      username: username.trim(),
      display_name: displayName.trim(),
    });
  };

  const displayError = actionError || queryError;

  return (
    <div className="flex flex-col gap-6">
      <ErrorBanner message={displayError} onDismiss={() => setActionError(null)} />

      <section className="p-5 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-4">
        <div>
          <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
            Create Dedicated AI Agent Bot
          </h2>
          <p className="text-xs text-zinc-500 mt-0.5">
            Create separate bot identities (e.g. <code className="font-semibold">@claude-planner</code>) to assign tasks, post distinct MCP comments, and attach to specific projects with the <code>agent</code> role.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              Bot username
            </span>
            <input
              type="text"
              required
              minLength={3}
              maxLength={64}
              pattern="^[a-zA-Z0-9._-]+$"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="claude-planner"
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
            />
          </label>

          <label className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
              Display name
            </span>
            <input
              type="text"
              required
              maxLength={120}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Claude Planner Bot"
              className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
            />
          </label>

          <button
            type="submit"
            disabled={createBot.isPending}
            className="h-9 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50"
          >
            {createBot.isPending ? (
              <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
            ) : (
              <Plus className="w-3.5 h-3.5" />
            )}
            <span>Create Bot</span>
          </button>
        </form>
      </section>

      <section className="rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
            Your AI Agent Bots ({bots.length})
          </h3>
        </div>

        {isLoading ? (
          <div className="py-8 text-center text-xs text-zinc-400">Loading bots...</div>
        ) : bots.length === 0 ? (
          <div className="py-10 px-6 text-center text-xs text-zinc-400">
            No dedicated AI Agent Bots yet. You can still mint Personal Access Tokens in the MCP Access Tokens tab, or create a bot above for team visibility.
          </div>
        ) : (
          <div className="divide-y divide-zinc-100 dark:divide-zinc-800">
            {bots.map((bot) => (
              <div
                key={bot.id}
                className="px-5 py-3.5 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-8 h-8 rounded-lg bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 flex items-center justify-center shrink-0">
                    <Bot className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50 flex items-center gap-2">
                      <span className="truncate">{bot.display_name}</span>
                      <span
                        className={`px-1.5 py-0.2 rounded text-[10px] font-semibold ${
                          bot.is_active
                            ? "bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300"
                            : "bg-zinc-100 dark:bg-zinc-800 text-zinc-500"
                        }`}
                      >
                        {bot.is_active ? "Active" : "Disabled"}
                      </span>
                    </div>
                    <div className="text-[11px] text-zinc-500">
                      @{bot.username} · Created {new Date(bot.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={() =>
                      toggleBotActive.mutate({ id: bot.id, isActive: !bot.is_active })
                    }
                    className="h-7 px-2.5 rounded-md border border-zinc-200 dark:border-zinc-800 text-[11px] font-medium text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 flex items-center gap-1"
                  >
                    <Power className="w-3 h-3" />
                    <span>{bot.is_active ? "Disable" : "Enable"}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      if (
                        window.confirm(
                          `Delete AI Agent Bot "${bot.display_name}" and revoke all its MCP tokens?`
                        )
                      ) {
                        deleteBot.mutate(bot.id);
                      }
                    }}
                    className="p-1.5 rounded-md text-zinc-400 hover:text-red-600 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                    aria-label="Delete bot"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
