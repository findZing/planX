/**
 * Consistent error message extraction helper for UI banners and mutation handlers.
 */

/**
 * Extract a human-readable error message from an unknown thrown value.
 *
 * @param err Unknown error object caught in a query, mutation, or async handler.
 * @param fallback Fallback message when err is not an Error instance.
 * @returns User-safe error string.
 */
export function getErrorMessage(err: unknown, fallback = "Something went wrong"): string {
  if (err instanceof Error && err.message.trim()) {
    return err.message;
  }
  if (typeof err === "string" && err.trim()) {
    return err;
  }
  return fallback;
}
