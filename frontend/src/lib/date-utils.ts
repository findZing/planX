/**
 * Pure date formatting and date arithmetic utilities (ISO YYYY-MM-DD).
 */

/**
 * Format a JavaScript Date into a local YYYY-MM-DD ISO string.
 *
 * @param d Date instance to format.
 * @returns ISO calendar date string (YYYY-MM-DD).
 */
export function toIsoDate(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

/**
 * Shift an ISO YYYY-MM-DD date string by a number of days.
 *
 * @param isoDate Base ISO date string.
 * @param deltaDays Positive or negative day offset.
 * @returns Shifted ISO YYYY-MM-DD date string.
 */
export function shiftIsoDate(isoDate: string, deltaDays: number): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  const next = new Date(y, m - 1, d + deltaDays);
  return toIsoDate(next);
}

/**
 * Shift a (year, month) pair by a number of months.
 *
 * @param year Four-digit year.
 * @param month Zero-based month index (0..11).
 * @param deltaMonths Positive or negative month offset.
 * @returns Normalized year and zero-based month pair.
 */
export function shiftMonth(
  year: number,
  month: number,
  deltaMonths: number
): { year: number; month: number } {
  const next = new Date(year, month + deltaMonths, 1);
  return { year: next.getFullYear(), month: next.getMonth() };
}

/**
 * Format an optional start/end ISO date pair into a concise human-readable range.
 *
 * @param start Optional start ISO date string.
 * @param end Optional end/due ISO date string.
 * @param fallback Label returned when both dates are empty.
 * @returns Formatted date range string.
 */
export function formatDateRange(
  start?: string | null,
  end?: string | null,
  fallback = "No dates"
): string {
  if (!start && !end) return fallback;
  if (start && end) return `${start} – ${end}`;
  return start ?? end ?? fallback;
}
