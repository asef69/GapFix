/**
 * Fetch wrapper for the GapFix backend.
 *
 * - Base URL from NEXT_PUBLIC_API_BASE_URL.
 * - Sends the anonymous-student cookie (credentials: "include").
 * - Parses the shared error shape (contract C9):
 *     { "error": { "code": "confidence_required", "message": "..." } }
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
  }
}

type ErrorBody = { error?: { code?: unknown; message?: unknown } };

function toApiError(status: number, body: unknown): ApiError {
  const err = (body as ErrorBody | null)?.error;
  if (err && typeof err.code === "string" && typeof err.message === "string") {
    return new ApiError(err.code, err.message, status);
  }
  return new ApiError(
    "unexpected_error",
    "Something went wrong. Please try again.",
    status,
  );
}

export async function apiFetch<T>(
  path: string,
  init: Omit<RequestInit, "body"> & { json?: unknown } = {},
): Promise<T> {
  const { json, headers, ...rest } = init;
  const finalHeaders = new Headers(headers);
  if (json !== undefined) finalHeaders.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: finalHeaders,
      body: json === undefined ? undefined : JSON.stringify(json),
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      "network_error",
      "Can't reach the server. Check your connection and try again.",
      0,
    );
  }

  if (response.status === 204) return undefined as T;

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // Non-JSON body: handled below.
  }

  if (!response.ok) throw toApiError(response.status, body);
  return body as T;
}

export const api = {
  get: <T>(path: string, init?: RequestInit) =>
    apiFetch<T>(path, { ...init, method: "GET" }),
  post: <T>(path: string, json?: unknown, init?: RequestInit) =>
    apiFetch<T>(path, { ...init, method: "POST", json }),
};

/** A friendly message for any thrown value. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "Something went wrong. Please try again.";
}
