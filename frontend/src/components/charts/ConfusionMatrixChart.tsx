// Heatmap confusion matrix.
import { Chart } from "./Chart";
import type { ConfusionMatrix } from "../../api/schema";
import * as echarts from "echarts";

export function ConfusionMatrixChart({
  cm,
  title,
}: {
  cm: ConfusionMatrix;
  title: string;
}) {
  const { labels, matrix } = cm;
  const data: [number, number, number][] = [];
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < matrix[i].length; j++) {
      data.push([j, i, matrix[i][j]]);
    }
  }
  const max = Math.max(1, ...matrix.flat());
  const option = {
    backgroundColor: "transparent",
    title: {
      text: title,
      textStyle: { color: "#cbd5e1", fontSize: 12 },
      left: "center",
    },
    tooltip: { position: "top" },
    grid: { left: 80, right: 20, top: 40, bottom: 60 },
    xAxis: {
      type: "category",
      data: labels,
      axisLabel: { color: "#cbd5e1", rotate: 30 },
    },
    yAxis: { type: "category", data: labels, axisLabel: { color: "#cbd5e1" } },
    visualMap: {
      min: 0,
      max,
      calculable: false,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      textStyle: { color: "#cbd5e1" },
    },
    series: [
      { type: "heatmap", data, emphasis: { itemStyle: { shadowBlur: 6 } } },
    ],
  };
  return <Chart option={option as echarts.EChartsOption} height={320} />;
}
