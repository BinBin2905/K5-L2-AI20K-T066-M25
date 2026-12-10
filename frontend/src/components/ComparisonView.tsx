// Component dùng chung: 1 hoặc 2 job + delta, dùng MetricLabel + màu delta theo glossary.
import { useJobResult } from "../hooks/useQueries";
import { WarningBadges, Badge } from "./ui/Badge";
import { Card } from "./ui/Card";
import { EmptyState } from "./ui/EmptyState";
import { ErrorBanner } from "./ui/ErrorBanner";
import { MAPChart } from "./charts/MAPChart";
import { LatencyChart } from "./charts/LatencyChart";
import { CorrectionChart } from "./charts/CorrectionChart";
import { PerClassChart } from "./charts/PerClassChart";
import { ThresholdSweepChart } from "./charts/ThresholdSweepChart";
import { ConfusionMatrixChart } from "./charts/ConfusionMatrixChart";
import { DetectionCountsTable } from "./charts/DetectionCountsTable";
import { MetricLabel } from "./ui/MetricLabel";
import { fmt, fmtDelta } from "../lib/format";
import { deltaClassFor, deltaKeyFor } from "../lib/delta";
import { slotColor } from "../lib/colors";
import type {
  CompareDelta,
  CompareJob,
  JobResultResponse,
} from "../api/schema";
import type { MetricKey } from "../content/glossary";

function Row({
  metricKey,
  label,
  value,
  deltaKey,
  delta,
}: {
  metricKey: MetricKey;
  label?: string;
  value: string;
  deltaKey?: string;
  delta?: CompareDelta;
}) {
  const dk = deltaKey ? deltaKeyFor(deltaKey) : null;
  const dv = deltaKey ? (delta?.[deltaKey] as number | null | undefined) : null;
  const colorClass = dk ? deltaClassFor(dk, dv) : "text-muted";
  return (
    <div>
      <div className="text-[11px] text-muted">
        <MetricLabel k={metricKey} name={label} />
      </div>
      <div className="text-sm font-mono">{value}</div>
      {deltaKey && (
        <div className={`text-[10px] font-mono ${colorClass}`}>
          Δ {fmtDelta(dv)}
        </div>
      )}
    </div>
  );
}

function KPI({
  job,
  delta,
  color,
}: {
  job: CompareJob;
  delta?: CompareDelta;
  color: string;
}) {
  const s = job.summary;
  return (
    <div className="bg-surface-2 border border-border rounded p-3 space-y-1">
      <div className="flex items-center gap-2">
        <span className="w-2 h-2 rounded-full" style={{ background: color }} />
        <span className="text-sm font-semibold">
          {job.slot ? `${job.slot} · ${job.model}` : job.model}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <Row
          metricKey="mAP"
          value={fmt(s.mAP, 4)}
          deltaKey="mAP"
          delta={delta}
        />
        <Row
          metricKey="mAP_50"
          value={fmt(s.mAP_50, 4)}
          deltaKey="mAP_50"
          delta={delta}
        />
        <Row
          metricKey="mAP_75"
          value={fmt(s.mAP_75, 4)}
          deltaKey="mAP_75"
          delta={delta}
        />
        <Row
          metricKey="correction_rate"
          value={fmt(s.correction_rate, 4)}
          deltaKey="correction_rate"
          delta={delta}
        />
        <Row
          metricKey="latency_p50"
          value={fmt(s.latency?.median_ms, 2)}
          deltaKey="latency_ms"
          delta={delta}
        />
        <Row metricKey="latency_p95" value={fmt(s.latency?.p95_ms, 2)} />
        <Row metricKey="fps" value={fmt(s.latency?.fps, 1)} />
      </div>
      <WarningBadges warnings={job.warnings} />
    </div>
  );
}

function DetailsPanels({
  result,
  label,
}: {
  result: JobResultResponse;
  label: string;
}) {
  const s = result.summary;
  return (
    <div className="space-y-4">
      <div className="grid gap-3 md:grid-cols-2">
        {s.threshold_sweep && s.threshold_sweep.length > 0 && (
          <div>
            <div className="text-xs mb-1">
              <MetricLabel k="threshold_sweep" />
            </div>
            <ThresholdSweepChart summary={s} modelLabel={label} />
          </div>
        )}
        {s.confusion_matrix && (
          <div>
            <div className="text-xs mb-1">
              <MetricLabel k="confusion_matrix" />
            </div>
            <ConfusionMatrixChart cm={s.confusion_matrix} title={label} />
          </div>
        )}
      </div>
      <div>
        <div className="text-xs mb-1">
          <MetricLabel k="tp" name="Detection counts" />
        </div>
        <DetectionCountsTable dc={s.detection_counts} />
      </div>
    </div>
  );
}

export function ComparisonView({ jobs }: { jobs: CompareJob[] }) {
  const r1 = useJobResult(jobs[0]?.job_id ?? null);
  const r2 = useJobResult(jobs[1]?.job_id ?? null);
  const results = [r1, r2];
  if (jobs.length === 0) return <EmptyState title="Chưa có dữ liệu so sánh" />;

  return (
    <div className="space-y-4">
      <div
        className={`grid gap-3 ${jobs.length === 2 ? "md:grid-cols-2" : ""}`}
      >
        {jobs.map((j, i) => (
          <KPI
            key={j.job_id}
            job={j}
            delta={j.delta ?? undefined}
            color={slotColor(i)}
          />
        ))}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title={<MetricLabel k="mAP" name="mAP metrics" />}>
          <MAPChart jobs={jobs} />
        </Card>
        <Card title={<MetricLabel k="latency_p50" name="Latency + stages" />}>
          <LatencyChart jobs={jobs} />
        </Card>
        <Card title={<MetricLabel k="correction_ops" />}>
          <CorrectionChart jobs={jobs} />
        </Card>
        <Card title={<MetricLabel k="ap_per_class" />}>
          <PerClassChart jobs={jobs} />
        </Card>
      </div>

      {results.map((r, i) => {
        const job = jobs[i];
        if (!job || !r.data) return null;
        return (
          <Card
            key={job.job_id}
            title={
              <span className="flex items-center gap-2">
                <Badge tone="accent">{job.slot ?? `#${i + 1}`}</Badge>
                <span>Chi tiết · {job.model}</span>
              </span>
            }
            right={r.error ? <ErrorBanner error={r.error} /> : null}
          >
            <DetailsPanels
              result={r.data}
              label={job.slot ? `${job.slot} · ${job.model}` : job.model}
            />
          </Card>
        );
      })}
    </div>
  );
}
