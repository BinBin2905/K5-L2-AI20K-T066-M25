// Series endpoints (openapi: schema rỗng — dùng kiểu mở rộng trong schema.d.ts).
import { http, qs } from "./client";
import type {
  SeriesCreateRequest,
  SeriesDetailResponse,
  SeriesListResponse,
  SeriesPatchRequest,
} from "./schema";

export const seriesKeys = {
  all: ["series"] as const,
  list: (offset: number, limit: number) =>
    ["series", "list", offset, limit] as const,
  detail: (id: string) => ["series", "detail", id] as const,
};

export const listSeries = (offset = 0, limit = 50) =>
  http.get<SeriesListResponse>(`/series${qs({ offset, limit })}`);

export const getSeries = (id: string) =>
  http.get<SeriesDetailResponse>(`/series/${encodeURIComponent(id)}`);

export const createSeries = (body: SeriesCreateRequest) =>
  http.post<SeriesDetailResponse>("/series", body);

export const patchSeries = (id: string, body: SeriesPatchRequest) =>
  http.patch<SeriesDetailResponse>(`/series/${encodeURIComponent(id)}`, body);

export const deleteSeries = (id: string, deleteJobs = false) =>
  http.del<Record<string, unknown>>(
    `/series/${encodeURIComponent(id)}${qs({ delete_jobs: deleteJobs })}`,
  );
