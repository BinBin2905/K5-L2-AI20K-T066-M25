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
    <div className="bg-surface px-3.5 py-3">
      <div className="text-[11px] text-muted">
        <MetricLabel k={metricKey} name={label} />
      </div>
      <div className="mt-1 font-mono text-[17px] leading-none tracking-tight text-fg tabular-nums">
        {value}
      </div>
      {deltaKey && (
        <div className={`mt-1.5 font-mono text-[10.5px] tabular-nums ${colorClass}`}>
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
    <div className="relative rounded-[20px] border border-border/80 bg-surface-2/40 shadow-card transition-colors duration-500 hover:border-border-strong">
      <span
        className="absolute inset-x-6 -top-px h-px"
        style={{ background: `linear-gradient(90deg, transparent, ${color}, transparent)` }}
      />
      <div className="flex items-center gap-2.5 px-4 pb-3 pt-4">
        <span
          className="grid h-7 w-7 shrink-0 place-items-center rounded-full font-mono text-[12px] font-semibold text-bg"
          style={{ background: color }}
        >
          {job.slot ?? "•"}
        </span>
        <span className="min-w-0 truncate font-mono text-[13px] font-medium text-fg">
          {job.model}
        </span>
      </div>
      <div className="mx-4 mb-4 grid grid-cols-2 gap-px rounded-lg border border-border bg-border sm:grid-cols-4 [&>div:first-child]:rounded-tl-lg [&>div:last-child]:rounded-br-lg [&>div:nth-child(2)]:rounded-tr-lg [&>div:nth-child(7)]:rounded-bl-lg sm:[&>div:nth-child(2)]:rounded-none sm:[&>div:nth-child(7)]:rounded-none sm:[&>div:nth-child(4)]:rounded-tr-lg sm:[&>div:nth-child(5)]:rounded-bl-lg">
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
        <div className="bg-surface" />
      </div>
      {job.warnings && job.warnings.length > 0 && (
        <div className="px-4 pb-4">
          <WarningBadges warnings={job.warnings} />
        </div>
      )}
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
            <div className="mb-2 text-xs font-medium text-fg-dim">
              <MetricLabel k="threshold_sweep" />
            </div>
            <ThresholdSweepChart summary={s} modelLabel={label} />
          </div>
        )}
        {s.confusion_matrix && (
          <div>
            <div className="mb-2 text-xs font-medium text-fg-dim">
              <MetricLabel k="confusion_matrix" />
            </div>
            <ConfusionMatrixChart cm={s.confusion_matrix} title={label} />
          </div>
        )}
      </div>
      <div>
        <div className="mb-2 text-xs font-medium text-fg-dim">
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
    <div className="space-y-4 animate-fade-in">
      <div
        className={`grid gap-3 ${jobs.length === 2 ? "xl:grid-cols-2" : ""}`}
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
        <Card icon="benchmark" tone="accent" title={<MetricLabel k="mAP" name="mAP metrics" />}>
          <MAPChart jobs={jobs} />
        </Card>
        <Card icon="chip" tone="accent-2" title={<MetricLabel k="latency_p50" name="Latency + stages" />}>
          <LatencyChart jobs={jobs} />
        </Card>
        <Card icon="edit" tone="accent-3" title={<MetricLabel k="correction_ops" />}>
          <CorrectionChart jobs={jobs} />
        </Card>
        <Card icon="layers" tone="accent" title={<MetricLabel k="ap_per_class" />}>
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
