"use client";

import React, { useState } from "react";
import { X } from "lucide-react";
import { useT } from "@/hooks/use-t";

interface WorkItemLabelsProps {
  labels: string[];
  onChange: (nextLabels: string[]) => void;
}

/**
 * Interactive tag list editor for adding and removing string labels on a WorkItem.
 *
 * @param props Current label list and update callback.
 */
export function WorkItemLabels({ labels, onChange }: WorkItemLabelsProps) {
  const t = useT();
  const [newLabel, setNewLabel] = useState("");

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = newLabel.trim();
    if (!clean || labels.includes(clean)) return;
    onChange([...labels, clean]);
    setNewLabel("");
  };

  return (
    <div className="flex flex-col gap-1.5">
      <span className="text-[11px] font-semibold text-zinc-500">{t("labels")}</span>
      <div className="flex flex-wrap gap-1.5 items-center">
        {labels.map((lbl) => (
          <span
            key={lbl}
            className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-[11px] font-medium flex items-center gap-1"
          >
            {lbl}
            <button
              type="button"
              onClick={() => onChange(labels.filter((x) => x !== lbl))}
              className="text-zinc-400 hover:text-zinc-900"
              aria-label={`Remove label ${lbl}`}
            >
              <X className="w-2.5 h-2.5" />
            </button>
          </span>
        ))}
        <form onSubmit={handleAdd}>
          <input
            type="text"
            value={newLabel}
            onChange={(e) => setNewLabel(e.target.value)}
            placeholder="+ Tag"
            className="w-16 h-6 px-1.5 rounded border border-dashed border-zinc-300 dark:border-zinc-700 bg-transparent text-[11px] focus:outline-none focus:w-24 transition-all"
          />
        </form>
      </div>
    </div>
  );
}
