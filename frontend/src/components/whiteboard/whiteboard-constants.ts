/**
 * Shared style maps, swatch definitions, and flow node ID helpers for the Whiteboard canvas.
 */

import type { NodeShape } from "@/types/planx";

export const NOTE_ID_PREFIX = "note-";

export const NODE_SHAPES: NodeShape[] = ["rectangle", "pill", "diamond", "circle"];

export const ACCENT_COLORS: Record<
  string,
  { border: string; badge: string; bar: string }
> = {
  monochrome: {
    border: "border-zinc-900 dark:border-zinc-100",
    badge: "bg-zinc-100 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100",
    bar: "bg-zinc-900 dark:bg-zinc-100",
  },
  blue: {
    border: "border-blue-600",
    badge: "bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
    bar: "bg-blue-600",
  },
  emerald: {
    border: "border-emerald-600",
    badge: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
    bar: "bg-emerald-600",
  },
  amber: {
    border: "border-amber-500",
    badge: "bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300",
    bar: "bg-amber-500",
  },
  violet: {
    border: "border-violet-600",
    badge: "bg-violet-50 text-violet-700 dark:bg-violet-950 dark:text-violet-300",
    bar: "bg-violet-600",
  },
  rose: {
    border: "border-rose-500",
    badge: "bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300",
    bar: "bg-rose-500",
  },
};

export const ACCENT_SWATCHES = [
  ["monochrome", "bg-zinc-900 dark:bg-zinc-100"],
  ["blue", "bg-blue-600"],
  ["emerald", "bg-emerald-600"],
  ["amber", "bg-amber-500"],
  ["violet", "bg-violet-600"],
  ["rose", "bg-rose-500"],
] as const;

export const NOTE_BG_COLORS: Record<string, string> = {
  warm_yellow:
    "bg-yellow-50 dark:bg-yellow-950/40 border-yellow-300 dark:border-yellow-700",
  neutral: "bg-zinc-50 dark:bg-zinc-900 border-zinc-300 dark:border-zinc-700",
  blue: "bg-blue-50 dark:bg-blue-950/40 border-blue-200 dark:border-blue-800",
  emerald:
    "bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800",
};

export const NOTE_SWATCHES = [
  ["warm_yellow", "bg-yellow-200"],
  ["neutral", "bg-zinc-200"],
  ["blue", "bg-blue-200"],
  ["emerald", "bg-emerald-200"],
] as const;

/**
 * Prefix a sticky note UUID so it never collides with stage node IDs in React Flow.
 *
 * @param noteId Sticky note UUID.
 * @returns Prefixed React Flow node ID.
 */
export function toNoteFlowId(noteId: string): string {
  return `${NOTE_ID_PREFIX}${noteId}`;
}

/**
 * Check whether a React Flow node ID represents a sticky note.
 *
 * @param flowId React Flow node ID.
 * @returns True if the ID starts with the note prefix.
 */
export function isNoteFlowId(flowId: string): boolean {
  return flowId.startsWith(NOTE_ID_PREFIX);
}

/**
 * Strip the note prefix from a React Flow node ID to recover the backend UUID.
 *
 * @param flowId React Flow node ID for a sticky note.
 * @returns Underlying WhiteboardNote UUID.
 */
export function parseNoteFlowId(flowId: string): string {
  return flowId.slice(NOTE_ID_PREFIX.length);
}
