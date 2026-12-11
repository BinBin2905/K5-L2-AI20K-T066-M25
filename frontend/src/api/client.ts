// HTTP client dùng fetch — ApiError đầy đủ field lỗi backend.
import type { Warning, CompareDiffItem } from "./schema";

export const API_URL: string =
  (import.meta.env.VITE_API_URL as string | undefined) ??
  "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  code: string;
  missing?: string[];
  invalid?: { field: string; reason: string }[];
  jobIds?: string[];
  diff?: CompareDiffItem[] | unknown;
  warnings?: Warning[];
  raw?: unknown;

  constructor(args: {
    status: number;
    code: string;
    message: string;
    missing?: string[];
    invalid?: { field: string; reason: string }[];
    jobIds?: string[];
    diff?: unknown;
    warnings?: Warning[];
    raw?: unknown;
  }) {
    super(args.message);
    this.name = "ApiError";
    this.status = args.status;
    this.code = args.code;
    this.missing = args.missing;
    this.invalid = args.invalid;
    this.jobIds = args.jobIds;
    this.diff = args.diff;
    this.warnings = args.warnings;
    this.raw = args.raw;
  }
}

export function apiUrl(path: string): string {
  return `${API_URL.replace(/\/$/, "")}${path}`;
}

export function absoluteUrl(urlOrPath: string): string {
  if (/^https?:\/\//i.test(urlOrPath)) return urlOrPath;
  return apiUrl(urlOrPath.startsWith("/") ? urlOrPath : `/${urlOrPath}`);
}

export function parseErrPayload(status: number, data: unknown): ApiError {
  if (data && typeof data === "object") {
    const o = data as Record<string, unknown>;
    const msg =
      typeof o.message === "string"
        ? o.message
        : typeof o.detail === "string"
          ? o.detail
          : `HTTP ${status}`;
    return new ApiError({
      status,
      code: typeof o.error === "string" ? o.error : `http_${status}`,
      message: msg,
      missing: Array.isArray(o.missing) ? (o.missing as string[]) : undefined,
      invalid: Array.isArray(o.invalid)
        ? (o.invalid as { field: string; reason: string }[])
        : undefined,
      jobIds: Array.isArray(o.job_ids) ? (o.job_ids as string[]) : undefined,
      diff: o.diff as unknown,
      warnings: Array.isArray(o.warnings)
        ? (o.warnings as Warning[])
        : undefined,
      raw: data,
    });
  }
  return new ApiError({
    status,
    code: `http_${status}`,
    message: `HTTP ${status}`,
    raw: data,
  });
}

type Json = unknown;

export async function request<T>(
  method: string,
  path: string,
  body?: Json,
  opts?: {
    signal?: AbortSignal;
    headers?: Record<string, string>;
    raw?: boolean;
  },
): Promise<T> {
  const headers: Record<string, string> = { ...(opts?.headers ?? {}) };
  let payload: BodyInit | undefined;
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  let res: Response;
  try {
    res = await fetch(apiUrl(path), {
      method,
      headers,
      body: payload,
      signal: opts?.signal,
    });
  } catch (e) {
    throw new ApiError({
      status: 0,
      code: "network_error",
      message: `Không kết nối được backend (${API_URL}). ${(e as Error).message}`,
    });
  }
  if (opts?.raw) {
    if (!res.ok) {
      const txt = await res.text();
      let data: unknown = txt;
      try {
        data = JSON.parse(txt);
      } catch {
        /* noop */
      }
      throw parseErrPayload(res.status, data);
    }
    return res as unknown as T;
  }
  const ctype = res.headers.get("content-type") ?? "";
  const data: unknown = ctype.includes("application/json")
    ? await res.json().catch(() => ({}))
    : await res.text();
  if (!res.ok) throw parseErrPayload(res.status, data);
  return data as T;
}

export const http = {
  get: <T>(p: string, o?: { signal?: AbortSignal }) =>
    request<T>("GET", p, undefined, o),
  post: <T>(p: string, b?: Json) => request<T>("POST", p, b),
  patch: <T>(p: string, b?: Json) => request<T>("PATCH", p, b),
  del: <T>(p: string) => request<T>("DELETE", p),
};

export function qs(
  params: Record<string, string | number | boolean | null | undefined>,
): string {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v === undefined || v === null || v === "") continue;
    s.set(k, String(v));
  }
  const out = s.toString();
  return out ? `?${out}` : "";
}
