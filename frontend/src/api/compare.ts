// Compare endpoints: JSON compare + CSV download URL.
import { absoluteUrl, http, qs } from "./client";
import type { CompareResponse, SeriesCompareResponse } from "./schema";

export const compareKeys = {
  group: (groupId: string) => ["compare", "group", groupId] as const,
  jobIds: (ids: string[]) => ["compare", "jobIds", ids.join(",")] as const,
  series: (id: string, baseline: string, rounds: string) =>
    ["compare", "series", id, baseline, rounds] as const,
};

export const compareGroup = (groupId: string) =>
  http.get<CompareResponse>(`/compare${qs({ group_id: groupId })}`);

export const compareJobIds = (ids: string[]) =>
  http.get<CompareResponse>(`/compare${qs({ job_ids: ids.join(",") })}`);

export const compareSeries = (
  id: string,
  baseline: "first" | "previous",
  rounds?: string,
) =>
  http.get<SeriesCompareResponse>(
    `/compare${qs({ series_id: id, baseline, rounds, format: "json" })}`,
  );

export function compareCsvUrl(args: {
  job_ids?: string;
  group_id?: string;
  series_id?: string;
  baseline?: "first" | "previous";
  rounds?: string;
}): string {
  return absoluteUrl(`/compare${qs({ ...args, format: "csv" })}`);
}

type Analysis = {
  focus: string;
  basis: string;
  before: number;
  after: number;
  trial: { conf: number; precision: number; recall: number; correction_rate: number } | null;
  gia_thuyet: string;
  thu_nghiem: string;
};

export const analyzePair = (baseline_id: string, candidate_id: string) =>
  http.post<Analysis>(`/compare/analysis${qs({ baseline_id, candidate_id })}`);
