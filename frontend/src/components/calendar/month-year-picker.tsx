"use client";

import React, { useEffect, useRef, useState } from "react";
import { Calendar as CalendarIcon, ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import { useUiStore } from "@/stores/ui-store";
import { useT } from "@/hooks/use-t";

const MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTHS_VI = ["Th1", "Th2", "Th3", "Th4", "Th5", "Th6", "Th7", "Th8", "Th9", "Th10", "Th11", "Th12"];

interface MonthYearPickerProps {
  year: number;
  monthIndex: number;
  projectStartDate?: string | null;
  onSelect: (year: number, monthIndex: number) => void;
}

/**
 * Interactive monochrome Month/Year Picker Popover for flexible Calendar navigation.
 *
 * @param props Active year, zero-based monthIndex, optional projectStartDate shortcut, and selection handler.
 */
export function MonthYearPicker({
  year,
  monthIndex,
  projectStartDate,
  onSelect,
}: MonthYearPickerProps) {
  const t = useT();
  const locale = useUiStore((s) => s.locale);
  const [open, setOpen] = useState(false);
  const [pickerYear, setPickerYear] = useState(year);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setPickerYear(year);
  }, [year]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const now = new Date();
  const currentYear = now.getFullYear();
  const currentMonth = now.getMonth();
  const yearOptions = Array.from({ length: 16 }, (_, idx) => currentYear - 5 + idx);
  if (!yearOptions.includes(pickerYear)) {
    yearOptions.push(pickerYear);
    yearOptions.sort((a, b) => a - b);
  }

  const label = new Date(year, monthIndex, 1).toLocaleDateString(
    locale === "vi" ? "vi-VN" : "en-US",
    { month: "long", year: "numeric" }
  );
  const months = locale === "vi" ? MONTHS_VI : MONTHS_EN;

  const handleJumpToday = () => {
    onSelect(currentYear, currentMonth);
    setOpen(false);
  };

  const handleJumpProjectStart = () => {
    if (!projectStartDate) return;
    const d = new Date(`${projectStartDate}T00:00:00`);
    if (!Number.isNaN(d.getTime())) {
      onSelect(d.getFullYear(), d.getMonth());
      setOpen(false);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="h-8 px-3 rounded-lg bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 text-xs font-bold flex items-center gap-2 hover:opacity-90 transition-opacity capitalize"
      >
        <CalendarIcon className="w-3.5 h-3.5" />
        <span>{label}</span>
        <ChevronDown className="w-3.5 h-3.5" />
      </button>

      {open && (
        <div className="absolute left-0 top-10 z-40 w-72 rounded-xl bg-white dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 shadow-2xl p-3 flex flex-col gap-3">
          {/* Year Switcher */}
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setPickerYear((y) => y - 1)}
              className="w-7 h-7 rounded-md border border-zinc-200 dark:border-zinc-800 flex items-center justify-center text-zinc-600 dark:text-zinc-300 hover:bg-zinc-50 dark:hover:bg-zinc-900"
              aria-label="Previous year"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>

            <select
              value={pickerYear}
              onChange={(e) => setPickerYear(Number(e.target.value))}
              className="h-7 px-2 rounded-md bg-transparent text-sm font-bold text-zinc-950 dark:text-zinc-50 focus:outline-none cursor-pointer"
            >
              {yearOptions.map((y) => (
                <option key={y} value={y} className="bg-white dark:bg-zinc-950">
                  {y}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setPickerYear((y) => y + 1)}
              className="w-7 h-7 rounded-md border border-zinc-200 dark:border-zinc-800 flex items-center justify-center text-zinc-600 dark:text-zinc-300 hover:bg-zinc-50 dark:hover:bg-zinc-900"
              aria-label="Next year"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* 4x3 Month Grid */}
          <div className="grid grid-cols-4 gap-1.5">
            {months.map((mLabel, idx) => {
              const isSelected = pickerYear === year && idx === monthIndex;
              const isCurrent = pickerYear === currentYear && idx === currentMonth;
              return (
                <button
                  key={mLabel}
                  type="button"
                  onClick={() => {
                    onSelect(pickerYear, idx);
                    setOpen(false);
                  }}
                  className={`h-8 rounded-md text-xs font-medium relative flex items-center justify-center transition-colors ${
                    isSelected
                      ? "bg-zinc-950 dark:bg-zinc-100 text-white dark:text-zinc-950 font-bold"
                      : "bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300 hover:border-zinc-500"
                  }`}
                >
                  <span>{mLabel}</span>
                  {isCurrent && !isSelected && (
                    <span className="w-1 h-1 rounded-full bg-zinc-950 dark:bg-zinc-100 absolute bottom-1" />
                  )}
                </button>
              );
            })}
          </div>

          {/* Quick Jump Footer */}
          <div className="flex items-center justify-between border-t border-zinc-100 dark:border-zinc-900 pt-2 text-[11px] font-semibold">
            <button
              type="button"
              onClick={handleJumpToday}
              className="text-zinc-950 dark:text-zinc-100 hover:underline"
            >
              {t("today")}
            </button>
            {projectStartDate && (
              <button
                type="button"
                onClick={handleJumpProjectStart}
                className="text-zinc-500 hover:text-zinc-950 dark:hover:text-zinc-100"
              >
                {t("projectStart")} →
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
