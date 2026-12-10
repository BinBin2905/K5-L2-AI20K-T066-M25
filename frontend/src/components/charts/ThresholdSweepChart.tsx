// Đường precision/recall/f1/correction_rate theo conf; đánh dấu best_f1_conf.
import { Chart } from "./Chart";
import type { Summary } from "../../api/schema";
import * as echarts from "echarts";

export function ThresholdSweepChart({
  summary,
  modelLabel,
}: {
  summary: Summary;
  modelLabel: string;
}) {
  const sw = summary.threshold_sweep ?? [];
  if (sw.length === 0) return null;
  const xs = sw.map((p) => p.conf);
  const option = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#cbd5e1" } },
    xAxis: { type: "category", data: xs, axisLabel: { color: "#cbd5e1" } },
    yAxis: { type: "value", axisLabel: { color: "#cbd5e1" } },
    series: [
      {
        name: "precision",
        type: "line",
        data: sw.map((p) => p.precision ?? null),
      },
      { name: "recall", type: "line", data: sw.map((p) => p.recall ?? null) },
      { name: "f1", type: "line", data: sw.map((p) => p.f1 ?? null) },
      {
        name: "correction_rate",
        type: "line",
        data: sw.map((p) => p.correction_rate ?? null),
      },
    ],
    title: {
      text: `${modelLabel}${summary.best_f1_conf != null ? ` · best_f1_conf=${summary.best_f1_conf}` : ""}`,
      textStyle: { color: "#cbd5e1", fontSize: 12 },
      left: "center",
    },
  };
  return <Chart option={option as echarts.EChartsOption} />;
}
