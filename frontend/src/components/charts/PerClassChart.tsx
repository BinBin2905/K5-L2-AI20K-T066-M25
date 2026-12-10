// Cột nhóm AP theo class.
import { Chart } from "./Chart";
import type { CompareJob } from "../../api/schema";
import { slotColor } from "../../lib/colors";
import * as echarts from "echarts";

export function PerClassChart({ jobs }: { jobs: CompareJob[] }) {
  const classSet = new Set<string>();
  for (const j of jobs) {
    const pc = j.summary.per_class ?? {};
    for (const k of Object.keys(pc)) classSet.add(k);
  }
  const classes = Array.from(classSet).sort();
  if (classes.length === 0) return null;
  const option = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#cbd5e1" } },
    xAxis: {
      type: "category",
      data: classes,
      axisLabel: { color: "#cbd5e1", rotate: 30 },
    },
    yAxis: { type: "value", axisLabel: { color: "#cbd5e1" } },
    series: jobs.map((j, i) => ({
      name: j.slot ? `${j.slot} · ${j.model}` : j.model,
      type: "bar",
      data: classes.map((c) => j.summary.per_class?.[c]?.AP ?? null),
      itemStyle: { color: slotColor(i) },
    })),
  };
  return <Chart option={option as echarts.EChartsOption} />;
}
