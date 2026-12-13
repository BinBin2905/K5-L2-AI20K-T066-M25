// Job endpoints: list/create/detail/result/logs/cancel/patch/delete/file helpers.
import { absoluteUrl, apiUrl, http, qs, request } from "./client";
import type {
  JobCreateRequest,
  JobCreateResponse,
  JobDetailResponse,
  JobListResponse,
  JobPatchRequest,
  JobResultResponse,
  OkResponse,
} from "./schema";

export const jobKeys = {
  all: ["jobs"] as const,
  list: (f: Record<string, string | number | null | undefined>) =>
    ["jobs", "list", f] as const,
  detail: (id: string) => ["jobs", "detail", id] as const,
  result: (id: string) => ["jobs", "result", id] as const,
  logs: (id: string, tail: number) => ["jobs", "logs", id, tail] as const,
};

export const listJobs = (f: {
  series_id?: string | null;
  group_id?: string | null;
  status?: string | null;
  model?: string | null;
  images_upload_id?: string | null;
  gt_upload_id?: string | null;
  offset?: number;
  limit?: number;
}) => http.get<JobListResponse>(`/jobs${qs(f)}`);

export const getJob = (id: string, signal?: AbortSignal) =>
  http.get<JobDetailResponse>(`/jobs/${encodeURIComponent(id)}`, { signal });

export const createJobs = (body: JobCreateRequest, key?: string) =>
  request<JobCreateResponse>("POST", "/jobs", body, key ? {headers: {"X-Image-Key": key}} : undefined);

export const getJobResult = (id: string) =>
  http.get<JobResultResponse>(`/jobs/${encodeURIComponent(id)}/result`);

export async function getJobLogs(id: string, tail = 200): Promise<string> {
  const res = await fetch(
    apiUrl(`/jobs/${encodeURIComponent(id)}/logs${qs({ tail })}`),
  );
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) {
    const j = (await res.json()) as { lines?: string[]; log?: string } | string;
    if (typeof j === "string") return j;
    if (Array.isArray(j.lines)) return j.lines.join("\n");
    if (typeof j.log === "string") return j.log;
    return JSON.stringify(j);
  }
  return res.text();
}

export const cancelJob = (id: string) =>
  http.post<OkResponse>(`/jobs/${encodeURIComponent(id)}/cancel`);

export const patchJob = (id: string, body: JobPatchRequest) =>
  http.patch<JobDetailResponse>(`/jobs/${encodeURIComponent(id)}`, body);

export const deleteJob = (id: string) =>
  http.del<OkResponse>(`/jobs/${encodeURIComponent(id)}`);

export function jobFilePath(jobId: string, path: string): string {
  return absoluteUrl(
    `/jobs/${encodeURIComponent(jobId)}/files/${encodeURIComponent(path)}`,
  );
}

export async function fetchJobFileText(
  jobId: string,
  path: string,
): Promise<string | null> {
  const res = await fetch(
    apiUrl(
      `/jobs/${encodeURIComponent(jobId)}/files/${encodeURIComponent(path)}`,
    ),
  );
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.text();
}
