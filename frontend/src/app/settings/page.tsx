"use client";

import React, { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, Bot, KeyRound, User as UserIcon } from "lucide-react";
import { TopTabBar } from "@/components/layout/top-tab-bar";
import { AgentBotsTab } from "@/components/settings/agent-bots-tab";
import { McpTokensTab } from "@/components/settings/mcp-tokens-tab";
import { ProfileSecurityTab } from "@/components/settings/profile-security-tab";
import { useT } from "@/hooks/use-t";

type SettingsTab = "profile" | "agents" | "mcp";

function SettingsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const t = useT();

  const initialTab = (searchParams.get("tab") as SettingsTab) || "mcp";
  const [activeTab, setActiveTab] = useState<SettingsTab>(
    ["profile", "agents", "mcp"].includes(initialTab) ? initialTab : "mcp"
  );

  const tabs: { id: SettingsTab; label: string; icon: typeof UserIcon }[] = [
    { id: "mcp", label: t("mcpTokens"), icon: KeyRound },
    { id: "agents", label: t("agentBots"), icon: Bot },
    { id: "profile", label: t("profileSecurity"), icon: UserIcon },
  ];

  const selectTab = (next: SettingsTab) => {
    setActiveTab(next);
    router.replace(`/settings?tab=${next}`, { scroll: false });
  };

  return (
    <div className="h-screen flex flex-col bg-zinc-50 dark:bg-zinc-950">
      <TopTabBar />

      <div className="flex-1 overflow-y-auto px-6 lg:px-12 py-8">
        <div className="max-w-4xl mx-auto flex flex-col gap-6">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => router.push("/")}
                className="w-8 h-8 rounded-lg bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 flex items-center justify-center text-zinc-600 dark:text-zinc-400 hover:text-zinc-950 dark:hover:text-zinc-50"
                aria-label="Back to Home"
              >
                <ArrowLeft className="w-4 h-4" />
              </button>
              <div>
                <h1 className="text-xl font-bold tracking-tight text-zinc-950 dark:text-zinc-50">
                  {t("settings")}
                </h1>
                <p className="text-xs text-zinc-500">
                  Manage your profile, Google/Gmail sign-in, dedicated AI Agent Bots, and MCP tokens.
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-1.5 border-b border-zinc-200 dark:border-zinc-800 pb-2">
            {tabs.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => selectTab(id)}
                className={`h-8 px-3 rounded-lg text-xs font-semibold flex items-center gap-2 transition-colors ${
                  activeTab === id
                    ? "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950"
                    : "text-zinc-600 dark:text-zinc-400 hover:bg-zinc-200/60 dark:hover:bg-zinc-800"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{label}</span>
              </button>
            ))}
          </div>

          {activeTab === "mcp" && <McpTokensTab />}
          {activeTab === "agents" && <AgentBotsTab />}
          {activeTab === "profile" && <ProfileSecurityTab />}
        </div>
      </div>
    </div>
  );
}

/**
 * User Settings page providing tabs for MCP Access Tokens, AI Agent Bots, and Profile/Google OAuth.
 */
export default function SettingsPage() {
  return (
    <Suspense fallback={<div className="h-screen bg-zinc-50 dark:bg-zinc-950" />}>
      <SettingsContent />
    </Suspense>
  );
}
