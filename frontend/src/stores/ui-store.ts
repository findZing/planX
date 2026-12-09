/**
 * Persistent UI store managing open Project tabs, sidebar states, Light/Dark theme, and EN/VI locale.
 */

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Locale } from "@/i18n/dictionary";

export interface ProjectTab {
  id: string;
  name: string;
}

interface UiState {
  theme: "light" | "dark";
  locale: Locale;
  openTabs: ProjectTab[];
  leftSidebarOpen: boolean;
  rightPanelOpen: boolean;
  toggleTheme: () => void;
  setLocale: (locale: Locale) => void;
  openProjectTab: (tab: ProjectTab) => void;
  renameProjectTab: (id: string, name: string) => void;
  closeProjectTab: (id: string) => void;
  toggleLeftSidebar: () => void;
  setRightPanelOpen: (open: boolean) => void;
  toggleRightPanel: () => void;
}

export const useUiStore = create<UiState>()(
  persist(
    (set) => ({
      theme: "light",
      locale: "en",
      openTabs: [],
      leftSidebarOpen: true,
      rightPanelOpen: true,

      toggleTheme: () =>
        set((state) => ({ theme: state.theme === "light" ? "dark" : "light" })),

      setLocale: (locale) => set({ locale }),

      openProjectTab: (tab) =>
        set((state) => {
          const exists = state.openTabs.find((t) => t.id === tab.id);
          if (exists) {
            return {
              openTabs: state.openTabs.map((t) =>
                t.id === tab.id ? { ...t, name: tab.name } : t
              ),
            };
          }
          return { openTabs: [...state.openTabs, tab] };
        }),

      renameProjectTab: (id, name) =>
        set((state) => ({
          openTabs: state.openTabs.map((t) => (t.id === id ? { ...t, name } : t)),
        })),

      closeProjectTab: (id) =>
        set((state) => ({
          openTabs: state.openTabs.filter((t) => t.id !== id),
        })),

      toggleLeftSidebar: () =>
        set((state) => ({ leftSidebarOpen: !state.leftSidebarOpen })),

      setRightPanelOpen: (open) => set({ rightPanelOpen: open }),

      toggleRightPanel: () =>
        set((state) => ({ rightPanelOpen: !state.rightPanelOpen })),
    }),
    {
      name: "planx-ui-state-v1",
      partialize: (state) => ({
        theme: state.theme,
        locale: state.locale,
        openTabs: state.openTabs,
        leftSidebarOpen: state.leftSidebarOpen,
        rightPanelOpen: state.rightPanelOpen,
      }),
    }
  )
);
