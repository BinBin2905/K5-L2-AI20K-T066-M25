// Latency P50/P95 + stages_ms cột chồng + FPS.
import { Chart } from "./Chart";
import type { CompareJob } from "../../api/schema";
import { slotColor } from "../../lib/colors";
import * as echarts from "echarts";

export function LatencyChart({ jobs }: { jobs: CompareJob[] }) {
  const labels = jobs.map((j) => (j.slot ? `${j.slot} · ${j.model}` : j.model));
  const option = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: {},
    grid: { left: 40, right: 20, top: 64, bottom: 40 },
    xAxis: { type: "category", data: labels },
    yAxis: [
      { type: "value", name: "ms" },
      {
        type: "value",
        name: "FPS",
        position: "right",
      },
    ],
    series: [
      ...jobs.map((j, i) => ({
        name: `P50 ${j.slot ?? j.model}`,
        type: "bar",
        data: jobs.map((x, k) =>
          k === i ? (x.summary.latency?.median_ms ?? null) : null,
        ),
        itemStyle: { color: slotColor(i) },
        stack: "p50",
      })),
      ...jobs.map((j, i) => ({
        name: `P95 ${j.slot ?? j.model}`,
        type: "bar",
        data: jobs.map((x, k) =>
          k === i ? (x.summary.latency?.p95_ms ?? null) : null,
        ),
        itemStyle: { color: slotColor(i), opacity: 0.5 },
        stack: "p95",
      })),
      ...(["preprocess", "inference", "postprocess"] as const).map((stage) => ({
        name: stage,
        type: "bar",
        stack: "stages",
        data: jobs.map((j) => j.summary.latency?.stages_ms?.[stage] ?? null),
      })),
      {
        name: "FPS",
        type: "line",
        yAxisIndex: 1,
        data: jobs.map((j) => j.summary.latency?.fps ?? null),
        symbol: "circle",
      },
    ],
  };
  return <Chart option={option as echarts.EChartsOption} />;
}
