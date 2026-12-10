// Biểu đồ cột nhóm mAP / mAP_50 / mAP_75.
import { Chart } from "./Chart";
import type { CompareJob } from "../../api/schema";
import { slotColor } from "../../lib/colors";
import * as echarts from "echarts";

export function MAPChart({ jobs }: { jobs: CompareJob[] }) {
  const metrics = ["mAP", "mAP_50", "mAP_75"] as const;
  const option = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#cbd5e1" } },
    xAxis: { type: "category", data: metrics, axisLabel: { color: "#cbd5e1" } },
    yAxis: { type: "value", axisLabel: { color: "#cbd5e1" } },
    series: jobs.map((j, idx) => ({
      name: j.slot ? `${j.slot} · ${j.model}` : j.model,
      type: "bar",
      data: metrics.map((m) => j.summary[m] ?? null),
      itemStyle: { color: slotColor(idx) },
    })),
  };
  return <Chart option={option as echarts.EChartsOption} />;
}
