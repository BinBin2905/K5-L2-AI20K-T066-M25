import { classKeys, classLabel, metricRows } from "../lib/csv";
import { CsvButton } from "./CsvButton";
import { METRIC_GROUPS } from "../content/metricGroups";
import { useState } from "react";
import type { CompareJob } from "../api/schema";
import { deltaClassFor } from "../lib/delta";
import { fmt, fmtDelta } from "../lib/format";
import { slotColor } from "../lib/colors";
import { Chart } from "./charts/Chart";
import { ConfusionMatrixChart } from "./charts/ConfusionMatrixChart";
import { MetricLabel } from "./ui/MetricLabel";
import { Tabs } from "./ui/Tabs";
import { WarningBadges } from "./ui/Badge";

export type MetricJob = CompareJob & { seriesLabel?: string };
const title = (job: MetricJob) => [job.seriesLabel, job.slot, job.model].filter(Boolean).join(" · ");
const color = (job: MetricJob, i: number) => slotColor(job.slot === "A" ? 0 : job.slot === "B" ? 1 : i);

export function MetricTabs({ jobs }: { jobs: MetricJob[] }) {
  const [tab, select] = useState("map");
  const visible = METRIC_GROUPS.filter((group) => jobs.some(({ summary: s, warnings }) =>
    group.rows(s).some((row) => row.value != null)
    || (group.sweep && s.threshold_sweep?.some((point) => group.sweep?.some((key) => point[key] != null)))
    || (group.confusion && s.confusion_matrix)
    || (group.classes && Object.values(s.per_class ?? {}).some(Boolean))
    || (group.warnings && warnings?.length)));
  const active = visible.find((group) => group.id === tab) ?? visible[0];
  if (!active) return <p>Chưa có thông số.</p>;
  const byJob = jobs.map((job) => active.rows(job.summary).filter((row) => row.value != null));
  const numeric = [...new Set(byJob.flatMap((rows) => rows.filter((row) => typeof row.value === "number").map((row) => row.label)))];
  const classNames = active.classes
    ? [...new Set(jobs.flatMap((job) => Object.entries(job.summary.per_class ?? {})
      .filter(([, value]) => value?.AP != null).map(([name]) => name)))] : [];
  const sweep = active.sweep?.flatMap((key) => jobs.flatMap((job, i) => {
    const points = job.summary.threshold_sweep?.flatMap((point) => point[key] == null ? [] : [[point.conf, point[key]]]) ?? [];
    return points.length ? [{ name: `${title(job)} · ${key}`, type: "line" as const, data: points,
      lineStyle: { color: color(job, i), type: job.delta ? "dashed" as const : "solid" as const } }] : [];
  })) ?? [];

  return <Tabs label="Thông số" items={visible.map((group) => ({ id: group.id,
    label: <MetricLabel k={group.key} name={group.title} compact /> }))} value={active.id} select={select}>
    <div className="min-w-0 space-y-4">
      <div className="flex justify-end">
        <CsvButton filename="ket-qua" rows={() => metricRows(jobs)}>Tải CSV tất cả chỉ số</CsvButton>
      </div>
      {numeric.length > 0 && jobs.length > 1 && <Chart option={{
        tooltip: { trigger: "axis" }, legend: {}, xAxis: { type: "category", data: numeric, axisLabel: { interval: 0, rotate: numeric.length > 5 ? 30 : 0 } },
        yAxis: { type: "value" }, series: jobs.map((job, i) => ({
          type: "bar", name: title(job), data: numeric.map((key) => {
            const value = byJob[i].find((row) => row.label === key)?.value;
            return typeof value === "number" ? value : null;
          }), itemStyle: { color: color(job, i), opacity: job.seriesLabel && job.delta ? .5 : 1 },
        })),
      }} />}
      {sweep.length > 0 && <Chart option={{ tooltip: { trigger: "axis" }, legend: {}, xAxis: { type: "value", name: "Confidence threshold (conf)", nameLocation: "middle", nameGap: 28 }, yAxis: { type: "value" }, series: sweep }} />}
      {classNames.length > 0 && <Chart option={{
        tooltip: { trigger: "axis" }, legend: {}, xAxis: { type: "category", data: classNames },
        yAxis: { type: "value", name: "AP" }, series: jobs.map((job, i) => ({
          type: "bar", name: title(job), data: classNames.map((name) => job.summary.per_class?.[name]?.AP ?? null),
          itemStyle: { color: color(job, i), opacity: job.seriesLabel && job.delta ? .5 : 1 },
        })),
      }} />}
      <div className="grid min-w-0 gap-3 lg:grid-cols-2">
        {jobs.map((job, i) => {
          const s = job.summary;
          const rows = byJob[i];
          const classes = active.classes ? Object.entries(s.per_class ?? {}).filter(([, item]) => item) : [];
          const matrix = active.confusion ? s.confusion_matrix : null;
          const warnings = active.warnings ? job.warnings : undefined;
          if (!rows.length && !classes.length && !matrix && !warnings?.length) return null;
          return <section key={job.job_id} className="min-w-0 overflow-auto rounded border border-border p-3">
            <h3 className="mb-2 break-words font-medium">{title(job)}</h3>
            {rows.length > 0 && <table className="w-full text-sm"><tbody>
              {rows.map((row) => {
                const delta = row.delta ? job.delta?.[row.delta] : null;
                return <tr key={row.label} className="border-t border-border">
                  <th scope="row" className="py-1 text-left">{row.key ? <MetricLabel k={row.key} name={row.label} /> : row.label}</th>
                  <td className="px-2 text-right">{typeof row.value === "number" ? fmt(row.value, 4) : row.value}</td>
                  {delta != null && <td className={row.key ? deltaClassFor(row.key, delta) : ""}>Δ {fmtDelta(delta)}</td>}
                </tr>;
              })}
            </tbody></table>}
            {matrix && <ConfusionMatrixChart cm={matrix} title={title(job)} />}
            {classes.length > 0 && <table className="w-full text-xs"><thead><tr><th>Lớp</th>{classKeys.filter((key) => classes.some(([, item]) => item?.[key] != null)).map((key) => <th key={key} className="px-2">{classLabel(key)}</th>)}</tr></thead>
              <tbody>{classes.map(([name, item]) => <tr key={name}><th scope="row">{name}</th>{classKeys.filter((key) => classes.some(([, entry]) => entry?.[key] != null)).map((key) => <td key={key} className="px-2 py-1 text-right">{fmt(item?.[key], 4)}</td>)}</tr>)}</tbody></table>}
            {warnings && <WarningBadges warnings={warnings} />}
          </section>;
        })}
      </div>
    </div>
  </Tabs>;
}
