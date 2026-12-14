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
      textStyle: { fontSize: 12 },
      left: "center",
    },
    tooltip: { position: "top", renderMode: "richText" },
    aria: { enabled: true, description: "Confusion Matrix. Hàng là Ground Truth, cột là Prediction." },
    grid: { left: 80, right: 20, top: 56, bottom: 92 },
    xAxis: {
      name: "Prediction", nameLocation: "middle", nameGap: 42,
      type: "category",
      data: labels,
      axisLabel: { rotate: 30 },
    },
    yAxis: { name: "GT", type: "category", inverse: true, data: labels },
    visualMap: {
      min: 0,
      max,
      calculable: false,
      orient: "horizontal",
      left: "center",
      bottom: 0,
    },
    series: [
      { type: "heatmap", data, emphasis: { itemStyle: { shadowBlur: 6 } } },
    ],
  };
  return <Chart option={option as echarts.EChartsOption} height={320} />;
}
