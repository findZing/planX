"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Home, Moon, Plus, Sun, X } from "lucide-react";
import { useUiStore } from "@/stores/ui-store";
import { useSseStatus } from "@/components/providers/app-providers";
import { useT } from "@/hooks/use-t";

interface TopTabBarProps {
  onQuickCreateProject?: () => void;
}

/**
 * Browser-like monochrome Top Bar showing Home tab, open Project tabs, SSE badge, EN/VI switcher, and Light/Dark toggle.
 *
 * @param props.onQuickCreateProject Optional callback triggered when clicking the '+' button.
 */
export function TopTabBar({ onQuickCreateProject }: TopTabBarProps) {
  const pathname = usePathname();
  const router = useRouter();
  const t = useT();
  const sseConnected = useSseStatus();

  const openTabs = useUiStore((s) => s.openTabs);
  const closeProjectTab = useUiStore((s) => s.closeProjectTab);
  const theme = useUiStore((s) => s.theme);
  const toggleTheme = useUiStore((s) => s.toggleTheme);
  const locale = useUiStore((s) => s.locale);
  const setLocale = useUiStore((s) => s.setLocale);
  const isHome = pathname === "/";

  const handleCloseTab = (e: React.MouseEvent, tabId: string) => {
    e.preventDefault();
    e.stopPropagation();
    closeProjectTab(tabId);
    if (pathname.startsWith(`/projects/${tabId}`)) {
      const remaining = openTabs.filter((tab) => tab.id !== tabId);
      if (remaining.length > 0) {
        router.push(`/projects/${remaining[remaining.length - 1].id}`);
      } else {
        router.push("/");
      }
    }
  };

  return (
    <header className="h-11 shrink-0 bg-zinc-100 dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 px-3 flex items-center justify-between select-none">
      <div className="flex items-center gap-1 h-full overflow-x-auto">
        <Link
          href="/"
          className={`h-8 px-3 rounded-t-lg mt-2.5 flex items-center gap-2 text-xs font-semibold transition-colors ${
            isHome
              ? "bg-white dark:bg-zinc-900 text-zinc-950 dark:text-zinc-50 border border-b-0 border-zinc-200 dark:border-zinc-800"
              : "text-zinc-600 dark:text-zinc-400 hover:text-zinc-950 dark:hover:text-zinc-100 mb-2.5 mt-0 rounded-md"
          }`}
        >
          <Home className="w-3.5 h-3.5" />
          <span>{t("home")}</span>
        </Link>

        {openTabs.map((tab) => {
          const active = pathname.startsWith(`/projects/${tab.id}`);
          return (
            <Link
              key={tab.id}
              href={`/projects/${tab.id}`}
              className={`group flex items-center gap-2 text-xs px-3 transition-colors max-w-[200px] ${
                active
                  ? "h-8 mt-2.5 rounded-t-lg bg-white dark:bg-zinc-900 text-zinc-950 dark:text-zinc-50 font-semibold border border-b-0 border-zinc-200 dark:border-zinc-800"
                  : "h-7 rounded-md text-zinc-600 dark:text-zinc-400 hover:bg-zinc-200/70 dark:hover:bg-zinc-800/70 font-medium"
              }`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                  active ? "bg-zinc-950 dark:bg-zinc-50" : "bg-zinc-400"
                }`}
              />
              <span className="truncate">{tab.name}</span>
              <button
                type="button"
                onClick={(e) => handleCloseTab(e, tab.id)}
                className="text-zinc-400 hover:text-zinc-950 dark:hover:text-zinc-50 p-0.5 rounded"
                aria-label={`Close ${tab.name}`}
              >
                <X className="w-3 h-3" />
              </button>
            </Link>
          );
        })}

        <button
          type="button"
          onClick={() => (onQuickCreateProject ? onQuickCreateProject() : router.push("/?new=1"))}
          className="w-7 h-7 rounded-md flex items-center justify-center text-zinc-500 hover:text-zinc-950 dark:hover:text-zinc-50 hover:bg-zinc-200/70 dark:hover:bg-zinc-800"
          title={t("newProject")}
        >
          <Plus className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-[11px] text-zinc-600 dark:text-zinc-400">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              sseConnected ? "bg-emerald-500" : "bg-zinc-400"
            }`}
          />
          <span>{t("sseSynced")}</span>
        </div>

        <div className="h-7 p-0.5 bg-zinc-200 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-md flex items-center gap-0.5">
          <button
            type="button"
            onClick={() => setLocale("en")}
            className={`px-2 py-0.5 rounded text-[11px] font-semibold transition-colors ${
              locale === "en"
                ? "bg-white dark:bg-zinc-100 text-zinc-950"
                : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            }`}
          >
            EN
          </button>
          <button
            type="button"
            onClick={() => setLocale("vi")}
            className={`px-2 py-0.5 rounded text-[11px] font-semibold transition-colors ${
              locale === "vi"
                ? "bg-white dark:bg-zinc-100 text-zinc-950"
                : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
            }`}
          >
            VI
          </button>
        </div>

        <button
          type="button"
          onClick={toggleTheme}
          className="w-7 h-7 rounded-md bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex items-center justify-center text-zinc-900 dark:text-zinc-100 hover:bg-zinc-50 dark:hover:bg-zinc-800"
          aria-label="Toggle Light/Dark theme"
        >
          {theme === "light" ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
        </button>
      </div>
    </header>
  );
}
