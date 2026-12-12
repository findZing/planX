"use client";

import React from "react";
import Link from "next/link";
import {
  Archive,
  KeyRound,
  LayoutGrid,
  LogOut,
  Search,
  Settings,
  Star,
  User,
} from "lucide-react";
import { useAuth } from "@/components/providers/auth-provider";
import { useT } from "@/hooks/use-t";

export type ProjectFilterMode = "all" | "starred" | "archived";

interface HomeSidebarProps {
  search: string;
  filter: ProjectFilterMode;
  onSearchChange: (next: string) => void;
  onFilterChange: (next: ProjectFilterMode) => void;
}

/**
 * Left navigation sidebar on the Home view with project search, filter tabs, MCP badge, and User account card.
 *
 * @param props Current search query, active filter mode, and change callbacks.
 * @returns Home sidebar JSX element.
 */
export function HomeSidebar({
  search,
  filter,
  onSearchChange,
  onFilterChange,
}: HomeSidebarProps) {
  const t = useT();
  const { user, logout } = useAuth();

  const navItems: { id: ProjectFilterMode; label: string; icon: typeof LayoutGrid }[] = [
    { id: "all", label: t("allProjects"), icon: LayoutGrid },
    { id: "starred", label: t("starred"), icon: Star },
    { id: "archived", label: t("archived"), icon: Archive },
  ];

  return (
    <aside className="w-60 shrink-0 bg-zinc-50 dark:bg-zinc-950 border-r border-zinc-200 dark:border-zinc-800 p-3 flex flex-col justify-between">
      <div className="flex flex-col gap-3.5">
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-zinc-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={t("searchProjects")}
            className="w-full h-8 pl-8 pr-3 rounded-lg bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs text-zinc-900 dark:text-zinc-100 placeholder:text-zinc-400 focus:outline-none focus:border-zinc-900 dark:focus:border-zinc-300"
          />
        </div>

        <nav className="flex flex-col gap-1">
          {navItems.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => onFilterChange(id)}
              className={`h-8 px-2.5 rounded-lg flex items-center gap-2.5 text-xs transition-colors ${
                filter === id
                  ? "bg-zinc-200/80 dark:bg-zinc-800 text-zinc-950 dark:text-zinc-50 font-semibold"
                  : "text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-900 font-medium"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="h-px bg-zinc-200 dark:bg-zinc-800" />

        <Link
          href="/settings?tab=mcp"
          className="p-2.5 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 hover:border-zinc-400 dark:hover:border-zinc-600 flex flex-col gap-1 transition-colors"
        >
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-semibold text-zinc-900 dark:text-zinc-100 flex items-center gap-1.5">
              <KeyRound className="w-3 h-3" />
              {t("mcpServer")}
            </span>
            <span className="flex items-center gap-1 text-zinc-500">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              {t("ready")}
            </span>
          </div>
          <code className="text-[10px] text-zinc-500">/mcp · Bearer Token</code>
          <span className="text-[10px] font-medium text-zinc-600 dark:text-zinc-400 underline underline-offset-2">
            {t("manageMcpTokens")}
          </span>
        </Link>
      </div>

      <div className="flex flex-col gap-2.5">
        {user && (
          <div className="p-2 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
            <Link
              href="/settings?tab=profile"
              className="flex items-center gap-2 min-w-0 flex-1 group"
              title={t("settings")}
            >
              {user.avatar_url ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={user.avatar_url}
                  alt={user.display_name}
                  className="w-7 h-7 rounded-md object-cover shrink-0"
                />
              ) : (
                <span className="w-7 h-7 rounded-md bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 flex items-center justify-center shrink-0">
                  <User className="w-3.5 h-3.5" />
                </span>
              )}
              <div className="flex flex-col leading-tight min-w-0">
                <span className="text-xs font-semibold text-zinc-950 dark:text-zinc-50 truncate group-hover:underline">
                  {user.display_name}
                </span>
                <span className="text-[10px] text-zinc-500 truncate">
                  @{user.username}
                </span>
              </div>
            </Link>
            <div className="flex items-center gap-0.5 shrink-0">
              <Link
                href="/settings?tab=profile"
                className="w-6 h-6 rounded flex items-center justify-center text-zinc-400 hover:text-zinc-950 dark:hover:text-zinc-50 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                aria-label={t("settings")}
                title={t("settings")}
              >
                <Settings className="w-3.5 h-3.5" />
              </Link>
              <button
                type="button"
                onClick={() => void logout()}
                className="w-6 h-6 rounded flex items-center justify-center text-zinc-400 hover:text-red-600 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                aria-label={t("signOut")}
                title={t("signOut")}
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}

        <div className="pt-2.5 border-t border-zinc-200 dark:border-zinc-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-md bg-zinc-950 dark:bg-zinc-50 text-white dark:text-zinc-950 flex items-center justify-center text-xs font-bold">
              X
            </div>
            <div className="flex flex-col leading-tight">
              <span className="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                planX
              </span>
              <span className="text-[10px] text-zinc-500">Self-hosted</span>
            </div>
          </div>
          <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-500">
            v1.1
          </span>
        </div>
      </div>
    </aside>
  );
}
