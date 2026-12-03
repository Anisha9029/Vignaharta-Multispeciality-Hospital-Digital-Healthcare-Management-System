/**
 * API client: credentials, token storage, silent refresh, uniform errors.
 */
export const API_BASE = "/api/v1";

export interface ApiError {
  code: string;
  message: string;
  request_id?: string;
}

export class RequestError extends Error {
  status: number;
  code: string;
  requestId?: string;
  data?: Record<string, unknown>;
  constructor(status: number, payload: ApiError, data?: Record<string, unknown>) {
    super(payload.message);
    this.status = status;
    this.code = payload.code;
    this.requestId = payload.request_id;
    this.data = data;
  }
}

const STORAGE_KEY = "vmh.auth";

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  role: string;
  full_name: string;
  public_id: string;
}

export function getSession(): AuthSession | null {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthSession;
  } catch {
    return null;
  }
}

export function setSession(s: AuthSession | null) {
  if (s) localStorage.setItem(STORAGE_KEY, JSON.stringify(s));
  else localStorage.removeItem(STORAGE_KEY);
}

let refreshPromise: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  const session = getSession();
  if (!session) return false;
  const resp = await fetch(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: session.refresh_token }),
  });
  if (!resp.ok) {
    setSession(null);
    return false;
  }
  const next = (await resp.json()) as AuthSession;
  setSession(next);
  return true;
}

export async function api<T = unknown>(
  path: string,
  options: RequestInit = {},
  retry = true,
): Promise<T> {
  const session = getSession();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = headers["Content-Type"] ?? "application/json";
  }
  if (session) headers["Authorization"] = `Bearer ${session.access_token}`;

  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (resp.status === 401 && retry && session) {
    if (refreshPromise === null) refreshPromise = tryRefresh();
    const refreshed = await refreshPromise;
    refreshPromise = null;
    if (refreshed) return api<T>(path, options, false);
  }

  if (resp.status === 204) return undefined as T;

  const text = await resp.text();
  let payload: unknown = null;
  try {
    payload = text ? JSON.parse(text) : null;
  } catch {
    payload = { error: { code: "BAD_RESPONSE", message: text.slice(0, 200) } };
  }

  if (!resp.ok) {
    const err = (payload as { error?: ApiError })?.error;
    // FastAPI default 422 validation errors come as { detail: [{ type, loc, msg, input }] }
    // without the custom `error` envelope. Surface the first validation message
    // so future failures are diagnosable instead of a generic "Request failed (422)".
    let fallback = err ?? { code: "UNKNOWN", message: `Request failed (${resp.status})` };
    // Surface the first validation problem from the custom `error.details` array
    // so failures are diagnosable instead of a generic "Please check the highlighted fields."
    if (err && Array.isArray((err as unknown as { details?: unknown[] }).details) && ((err as unknown as { details: unknown[] }).details.length > 0)) {
      const details = (err as unknown as { details: Array<{ msg?: string; loc?: unknown[] }> }).details;
      const first = details[0];
      const field = Array.isArray(first?.loc) ? first.loc.join(".") : "";
      const msg = first?.msg ? `${first.msg}${field ? ` (${field})` : ""}` : err.message;
      fallback = { ...err, message: msg };
    }
    if (!err && Array.isArray((payload as { detail?: unknown })?.detail)) {
      const details = (payload as { detail: Array<{ msg?: string; loc?: unknown[] }> }).detail;
      const first = details[0];
      const field = Array.isArray(first?.loc) ? first.loc.join(".") : "";
      const msg = first?.msg ? `${first.msg}${field ? ` (${field})` : ""}` : `Request failed (${resp.status})`;
      fallback = { code: "VALIDATION_ERROR", message: msg };
    }
    throw new RequestError(resp.status, fallback, payload as Record<string, unknown>);
  }
  return payload as T;
}

export const get = <T>(path: string) => api<T>(path);
export const post = <T>(path: string, body?: unknown) =>
  api<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });
export const put = <T>(path: string, body?: unknown) =>
  api<T>(path, { method: "PUT", body: JSON.stringify(body) });
export const del = <T>(path: string) => api<T>(path, { method: "DELETE" });

/** Authenticated binary download (PDF/CSV exports). */
export async function download(path: string, filename: string, retry = true): Promise<void> {
  const session = getSession();
  const headers: Record<string, string> = {};
  if (session) headers["Authorization"] = `Bearer ${session.access_token}`;
  const resp = await fetch(`${API_BASE}${path}`, { headers });
  if (resp.status === 401 && retry && session) {
    if (refreshPromise === null) refreshPromise = tryRefresh();
    const refreshed = await refreshPromise;
    refreshPromise = null;
    if (refreshed) return download(path, filename, false);
  }
  if (!resp.ok) {
    const text = await resp.text();
    let message = `Download failed (${resp.status})`;
    try {
      const payload = JSON.parse(text);
      message = payload?.error?.message ?? payload?.detail?.message ?? message;
    } catch {
      /* keep fallback */
    }
    throw new Error(message);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
