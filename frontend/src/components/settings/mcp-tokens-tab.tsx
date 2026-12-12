"use client";

import React, { useState } from "react";
import { Bot, Check, Copy, KeyRound, Loader2, Plus, Trash2, User as UserIcon } from "lucide-react";
import { useAuth } from "@/components/providers/auth-provider";
import { ErrorBanner } from "@/components/ui/error-banner";
import { useMcpTokens } from "@/hooks/settings/use-mcp-tokens";
import type { McpScope, McpTokenCreated } from "@/types/planx";

/**
 * Management panel for Scoped Personal Access Tokens and AI Agent Bot MCP Bearer Keys.
 *
 * @returns Settings tab UI for minting, inspecting, and revoking MCP tokens.
 */
export function McpTokensTab() {
  const { user } = useAuth();

  const [name, setName] = useState("");
  const [actorUserId, setActorUserId] = useState<string>("");
  const [accessMode, setAccessMode] = useState<"read_write" | "read_only">("read_write");
  const [scopeAllProjects, setScopeAllProjects] = useState(true);
  const [selectedProjectIds, setSelectedProjectIds] = useState<string[]>([]);
  const [expiresInDays, setExpiresInDays] = useState<string>("90");
  const [createdToken, setCreatedToken] = useState<McpTokenCreated | null>(null);
  const [copiedKey, setCopiedKey] = useState<"token" | "config" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const {
    tokens,
    bots,
    projects,
    isLoading,
    queryError,
    createToken,
    revokeToken,
  } = useMcpTokens({
    onCreated: (created) => {
      setCreatedToken(created);
      setName("");
      setSelectedProjectIds([]);
      setScopeAllProjects(true);
      setActionError(null);
    },
    onError: setActionError,
  });

  const toggleProjectId = (pid: string) => {
    setSelectedProjectIds((prev) =>
      prev.includes(pid) ? prev.filter((id) => id !== pid) : [...prev, pid]
    );
  };

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    if (!scopeAllProjects && selectedProjectIds.length === 0) {
      setActionError("Select at least one project or switch back to All accessible projects.");
      return;
    }

    const scopes: McpScope[] =
      accessMode === "read_only" ? ["mcp:read"] : ["mcp:read", "mcp:write"];
    createToken.mutate({
      name: name.trim(),
      actor_user_id: actorUserId || null,
      scopes,
      project_ids: scopeAllProjects ? null : selectedProjectIds,
      expires_in_days: expiresInDays === "never" ? null : Number(expiresInDays),
    });
  };

  const copyText = async (text: string, kind: "token" | "config") => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(kind);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch (err: unknown) {
      console.error("Clipboard write failed:", err);
      setActionError("Clipboard copy failed. Please copy the text manually.");
    }
  };

  const activeBots = bots.filter((b) => b.is_active);
  const projectMap = new Map(projects.map((p) => [p.id, p.name]));
  const displayError = actionError || queryError;

  return (
    <div className="flex flex-col gap-6">
      <ErrorBanner message={displayError} onDismiss={() => setActionError(null)} />

      {createdToken && (
        <section className="p-5 rounded-xl bg-zinc-950 dark:bg-zinc-900 text-zinc-50 border border-zinc-800 flex flex-col gap-3.5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold">
                MCP Token Created — Copy it now (shown only once)
              </h3>
              <p className="text-xs text-zinc-400 mt-0.5">
                Identity: <strong>{createdToken.actor.display_name}</strong> (@
                {createdToken.actor.username}) · Scopes: {createdToken.scopes.join(", ")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setCreatedToken(null)}
              className="text-xs text-zinc-400 hover:text-white"
            >
              Dismiss
            </button>
          </div>

          <div className="flex items-center gap-2">
            <code className="flex-1 px-3 py-2 rounded-lg bg-zinc-900 dark:bg-zinc-950 border border-zinc-800 text-xs font-mono break-all">
              {createdToken.raw_token}
            </code>
            <button
              type="button"
              onClick={() => void copyText(createdToken.raw_token, "token")}
              className="h-9 px-3 rounded-lg bg-white text-zinc-950 text-xs font-semibold flex items-center gap-1.5 shrink-0"
            >
              {copiedKey === "token" ? (
                <Check className="w-3.5 h-3.5" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
              <span>{copiedKey === "token" ? "Copied" : "Copy Token"}</span>
            </button>
          </div>

          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold text-zinc-300">
                MCP Client Config (Antigravity / Cursor / Claude Code / Windsurf)
              </span>
              <button
                type="button"
                onClick={() =>
                  void copyText(JSON.stringify(createdToken.client_config, null, 2), "config")
                }
                className="text-[11px] font-semibold text-zinc-300 hover:text-white flex items-center gap-1"
              >
                {copiedKey === "config" ? (
                  <Check className="w-3 h-3" />
                ) : (
                  <Copy className="w-3 h-3" />
                )}
                <span>{copiedKey === "config" ? "Copied JSON" : "Copy JSON"}</span>
              </button>
            </div>
            <pre className="p-3 rounded-lg bg-zinc-900 dark:bg-zinc-950 border border-zinc-800 text-[11px] font-mono overflow-x-auto text-zinc-200">
              {JSON.stringify(createdToken.client_config, null, 2)}
            </pre>
          </div>
        </section>
      )}

      <section className="p-5 rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-4">
        <div>
          <h2 className="text-sm font-bold text-zinc-950 dark:text-zinc-50">
            Generate MCP Bearer Token
          </h2>
          <p className="text-xs text-zinc-500 mt-0.5">
            Connect AI Agents to <code>/mcp</code> with <code>Authorization: Bearer plx_live_...</code>. Permissions are the intersection of token scopes and project membership roles.
          </p>
        </div>

        <form onSubmit={handleCreate} className="flex flex-col gap-3.5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Token name
              </span>
              <input
                type="text"
                required
                maxLength={120}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Cursor MacBook / Antigravity"
                className="h-9 px-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
              />
            </label>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Acting identity
              </span>
              <select
                value={actorUserId}
                onChange={(e) => setActorUserId(e.target.value)}
                className="h-9 px-2.5 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
              >
                <option value="">
                  Personal Access Token — {user?.display_name} (@{user?.username})
                </option>
                {activeBots.map((bot) => (
                  <option key={bot.id} value={bot.id}>
                    AI Agent Bot — {bot.display_name} (@{bot.username})
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Scopes
              </span>
              <select
                value={accessMode}
                onChange={(e) =>
                  setAccessMode(e.target.value as "read_write" | "read_only")
                }
                className="h-9 px-2.5 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
              >
                <option value="read_write">Read &amp; Write (mcp:read, mcp:write)</option>
                <option value="read_only">Read-only (mcp:read)</option>
              </select>
            </label>

            <label className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Expiration
              </span>
              <select
                value={expiresInDays}
                onChange={(e) => setExpiresInDays(e.target.value)}
                className="h-9 px-2.5 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-xs"
              >
                <option value="30">30 days</option>
                <option value="90">90 days</option>
                <option value="365">1 year</option>
                <option value="never">No expiration</option>
              </select>
            </label>
          </div>

          <div className="p-3 rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
                Project scope
              </span>
              <div className="flex items-center gap-3 text-xs">
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    checked={scopeAllProjects}
                    onChange={() => setScopeAllProjects(true)}
                  />
                  <span>All accessible projects</span>
                </label>
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    checked={!scopeAllProjects}
                    onChange={() => setScopeAllProjects(false)}
                  />
                  <span>Selected projects only</span>
                </label>
              </div>
            </div>

            {!scopeAllProjects && (
              <div className="flex flex-wrap gap-2 pt-1">
                {projects.length === 0 ? (
                  <span className="text-[11px] text-zinc-400">No projects found.</span>
                ) : (
                  projects.map((p) => {
                    const checked = selectedProjectIds.includes(p.id);
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => toggleProjectId(p.id)}
                        className={`px-2.5 py-1 rounded-md text-[11px] font-medium border transition-colors ${
                          checked
                            ? "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 border-zinc-950 dark:border-zinc-100"
                            : "bg-white dark:bg-zinc-900 text-zinc-700 dark:text-zinc-300 border-zinc-200 dark:border-zinc-800"
                        }`}
                      >
                        {p.name}
                      </button>
                    );
                  })
                )}
              </div>
            )}
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={createToken.isPending}
              className="h-9 px-4 rounded-lg bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
            >
              {createToken.isPending ? (
                <Loader2 className="w-3.5 h-3.5 motion-safe:animate-spin" />
              ) : (
                <Plus className="w-3.5 h-3.5" />
              )}
              <span>Generate Token</span>
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-xl bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800">
          <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
            Active &amp; Past Tokens ({tokens.length})
          </h3>
        </div>

        {isLoading ? (
          <div className="py-8 text-center text-xs text-zinc-400">Loading tokens...</div>
        ) : tokens.length === 0 ? (
          <div className="py-10 text-center text-xs text-zinc-400">
            No MCP tokens generated yet.
          </div>
        ) : (
          <div className="divide-y divide-zinc-100 dark:divide-zinc-800">
            {tokens.map((tok) => {
              const isBot = tok.actor.actor_type === "agent";
              return (
                <div
                  key={tok.id}
                  className="px-5 py-3.5 flex items-center justify-between gap-4"
                >
                  <div className="min-w-0 flex flex-col gap-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <KeyRound className="w-3.5 h-3.5 text-zinc-500 shrink-0" />
                      <span className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                        {tok.name}
                      </span>
                      <code className="px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-[10px] text-zinc-600 dark:text-zinc-300">
                        {tok.token_prefix}…
                      </code>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          tok.is_active
                            ? "bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300"
                            : "bg-zinc-100 dark:bg-zinc-800 text-zinc-500"
                        }`}
                      >
                        {tok.is_active
                          ? "Active"
                          : tok.revoked_at
                            ? "Revoked"
                            : "Expired"}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 flex-wrap text-[11px] text-zinc-500">
                      <span className="inline-flex items-center gap-1">
                        {isBot ? <Bot className="w-3 h-3" /> : <UserIcon className="w-3 h-3" />}
                        {tok.actor.display_name} (@{tok.actor.username})
                      </span>
                      <span>·</span>
                      <span>{tok.scopes.join(", ")}</span>
                      <span>·</span>
                      <span>
                        {tok.project_ids
                          ? `Projects: ${tok.project_ids
                              .map((pid) => projectMap.get(pid) || pid.slice(0, 8))
                              .join(", ")}`
                          : "All accessible projects"}
                      </span>
                      {tok.last_used_at && (
                        <>
                          <span>·</span>
                          <span>Last used {new Date(tok.last_used_at).toLocaleString()}</span>
                        </>
                      )}
                    </div>
                  </div>

                  {tok.is_active && (
                    <button
                      type="button"
                      onClick={() => {
                        if (window.confirm(`Revoke MCP token "${tok.name}" immediately?`)) {
                          revokeToken.mutate(tok.id);
                        }
                      }}
                      disabled={revokeToken.isPending}
                      className="h-7 px-2.5 rounded-md border border-zinc-200 dark:border-zinc-800 text-[11px] font-semibold text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 flex items-center gap-1 shrink-0"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span>Revoke</span>
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
