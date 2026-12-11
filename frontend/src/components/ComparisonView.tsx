import { useJobResult } from "../hooks/useQueries";
import { ErrorBanner } from "./ui/ErrorBanner";
import { MetricTabs, type MetricJob } from "./MetricTabs";

export function ComparisonView({ jobs, jobId }: { jobs: MetricJob[]; jobId?: string }) {
  const result = useJobResult(jobId ?? null);
  if (result.error) return <ErrorBanner error={result.error} />;
  if (result.isLoading) return <p>Đang nạp kết quả…</p>;
  const summary = result.data?.summary;
  return <MetricTabs jobs={summary && jobId ? [{ job_id: jobId, model: summary.model, summary }] : jobs} />;
}
