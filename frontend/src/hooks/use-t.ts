"use client";

import { useCallback } from "react";
import { DICTIONARY, type TranslationKey } from "@/i18n/dictionary";
import { useUiStore } from "@/stores/ui-store";

/**
 * Retrieve a memoized localized string lookup function for the active EN / VI locale.
 *
 * @returns Stable translation lookup callback bound to the current locale.
 */
export function useT(): (key: TranslationKey) => string {
  const locale = useUiStore((s) => s.locale);
  return useCallback((key: TranslationKey) => DICTIONARY[locale][key], [locale]);
}
