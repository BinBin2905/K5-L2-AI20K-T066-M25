// correction_rate + cột chồng correction.ops.
import { Chart } from "./Chart";
import type { CompareJob } from "../../api/schema";
import { slotColor } from "../../lib/colors";
import * as echarts from "echarts";

export function CorrectionChart({ jobs }: { jobs: CompareJob[] }) {
  const labels = jobs.map((j) => (j.slot ? `${j.slot} · ${j.model}` : j.model));
  const ops = ["class_fix", "box_fix", "delete", "add"] as const;
  const option = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#cbd5e1" } },
    grid: { left: 40, right: 20, top: 40, bottom: 40 },
    xAxis: { type: "category", data: labels, axisLabel: { color: "#cbd5e1" } },
    yAxis: [
      { type: "value", name: "ops", axisLabel: { color: "#cbd5e1" } },
      {
        type: "value",
        name: "rate",
        position: "right",
        axisLabel: { color: "#cbd5e1" },
      },
    ],
    series: [
      ...ops.map((op) => ({
        name: op,
        type: "bar",
        stack: "ops",
        data: jobs.map((j) => j.summary.correction?.ops?.[op] ?? null),
      })),
      {
        name: "correction_rate",
        type: "line",
        yAxisIndex: 1,
        data: jobs.map((j, i) => ({
          value: j.summary.correction_rate ?? null,
          itemStyle: { color: slotColor(i) },
        })),
      },
    ],
  };
  return <Chart option={option as echarts.EChartsOption} />;
}
