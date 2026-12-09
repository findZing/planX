/**
 * Shared HTTP transport, URL resolution, and structured error parsing for planX API modules.
 */

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  /**
   * Construct a typed API error from a failed HTTP response.
   *
   * @param message Human-readable error message.
   * @param status HTTP status code.
   * @param code Machine-readable error code returned by the backend.
   * @param details Optional structured diagnostic metadata.
   */
  constructor(
    message: string,
    status: number,
    code = "API_ERROR",
    details: Record<string, unknown> = {}
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

/**
 * Resolve the backend base URL from public env var.
 *
 * @returns Backend HTTP origin without trailing slash.
 */
export function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
}

/**
 * Resolve a backend-relative upload URL into an absolute image URL.
 *
 * @param url Relative or absolute image URL.
 * @returns Fully qualified URL.
 */
export function resolveMediaUrl(url: string): string {
  if (url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }
  return `${getApiBaseUrl()}${url.startsWith("/") ? "" : "/"}${url}`;
}

/**
 * Parse a non-2xx Fetch Response into a typed ApiError.
 *
 * @param res Failed Fetch Response.
 * @param fallbackPrefix Default message prefix when body lacks error details.
 * @param defaultCode Default machine error code.
 * @returns Structured ApiError instance.
 */
export async function parseErrorResponse(
  res: Response,
  fallbackPrefix = "Request failed",
  defaultCode = "HTTP_ERROR"
): Promise<ApiError> {
  let message = `${fallbackPrefix} (${res.status})`;
  let code = defaultCode;
  let details: Record<string, unknown> = {};

  try {
    const body = await res.json();
    if (body?.error?.message) {
      message = body.error.message;
      code = body.error.code || code;
      details = body.error.details || {};
    } else if (body?.detail) {
      message =
        typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    }
  } catch {
    // Keep fallback status message when response body is non-JSON.
  }

  return new ApiError(message, res.status, code, details);
}

/**
 * Execute a JSON HTTP request against the planX FastAPI backend.
 *
 * @param path API path starting with '/api/v1/...'.
 * @param init Optional Fetch RequestInit overrides.
 * @returns Parsed JSON payload typed as T (or undefined for 204 responses).
 */
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!res.ok) {
    throw await parseErrorResponse(res);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}
