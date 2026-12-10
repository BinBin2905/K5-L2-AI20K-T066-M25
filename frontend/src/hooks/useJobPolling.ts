// Polling một nhóm job (tối đa 2). Dừng khi mọi job kết thúc.
import { useQueries } from "@tanstack/react-query";
import { getJob, jobKeys } from "../api/jobs";
import type { JobDetailResponse } from "../api/schema";

const FINAL = new Set(["done", "failed", "cancelled"]);

export function useJobPolling(jobIds: string[]) {
  const queries = useQueries({
    queries: jobIds.map((id) => ({
      queryKey: jobKeys.detail(id),
      queryFn: ({ signal }: { signal?: AbortSignal }) => getJob(id, signal),
      // Poll 2s nếu bất kỳ job nào chưa kết thúc (chỉ nhóm này).
      refetchInterval: (query: { state: { data?: JobDetailResponse } }) => {
        const d = query.state.data;
        if (!d) return 2000;
        return FINAL.has(d.status) ? false : 2000;
      },
      refetchIntervalInBackground: true,
    })),
  });

  const jobs = queries
    .map((q) => q.data)
    .filter((d): d is JobDetailResponse => Boolean(d));
  const allDone =
    jobs.length === jobIds.length && jobs.every((j) => FINAL.has(j.status));

  return { queries, jobs, allDone };
}
