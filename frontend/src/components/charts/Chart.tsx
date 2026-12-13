// Wrapper ECharts có ResizeObserver + theme lấy màu từ bộ giao diện đang chọn.
import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import type { EChartsOption } from "echarts";
import { BarChart, HeatmapChart, LineChart } from "echarts/charts";
import { GridComponent, LegendComponent, TitleComponent, TooltipComponent, VisualMapComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import { cssColor, useTheme, type ThemeId } from "../../lib/theme";

echarts.use([BarChart, HeatmapChart, LineChart, GridComponent, LegendComponent, TitleComponent,
  TooltipComponent, VisualMapComponent, CanvasRenderer]);

const FONT = '"Be Vietnam Pro", ui-sans-serif, system-ui, sans-serif';

const registered = new Set<string>();

// Tạo theme ECharts từ biến CSS hiện tại (gọi sau khi data-theme đã đổi).
function ensureTheme(id: ThemeId): string {
  const name = `lab-${id}`;
  if (registered.has(name)) return name;
  registered.add(name);
  const text = cssColor("muted");
  const axis = cssColor("border-strong");
  const grid = cssColor("fg", 0.06);
  echarts.registerTheme(name, {
    // 3 màu nhấn của theme trước, rồi các màu phụ. Slot A/B có màu riêng (lib/colors).
    color: [
      cssColor("accent"),
      cssColor("accent-2"),
      cssColor("accent-3"),
      "#3dd68c",
      "#e8d29a",
      "#fb7185",
      "#7dd3fc",
      "#c4b5fd",
    ],
    backgroundColor: "transparent",
    textStyle: { fontFamily: FONT, color: text },
    title: { textStyle: { color: text, fontWeight: 500, fontSize: 12 } },
    legend: {
      textStyle: { color: text, fontSize: 11 },
      icon: "roundRect",
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 14,
      inactiveColor: cssColor("border-strong"),
    },
    tooltip: {
      backgroundColor: cssColor("surface-2", 0.96),
      borderColor: axis,
      borderWidth: 1,
      padding: [8, 10],
      textStyle: { color: cssColor("fg"), fontSize: 12, fontFamily: FONT },
      extraCssText:
        "border-radius:8px;box-shadow:0 12px 32px -8px rgba(0,0,0,.6);backdrop-filter:blur(6px);",
      axisPointer: {
        lineStyle: { color: cssColor("muted", 0.6), type: "dashed" },
        crossStyle: { color: cssColor("muted", 0.6) },
        shadowStyle: { color: cssColor("fg", 0.04) },
      },
    },
    categoryAxis: {
      axisLine: { show: true, lineStyle: { color: axis } },
      axisTick: { show: false },
      axisLabel: { color: text, fontSize: 11 },
      splitLine: { show: false },
    },
    valueAxis: {
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: text, fontSize: 11 },
      splitLine: { show: true, lineStyle: { color: grid, type: "dashed" } },
      nameTextStyle: { color: text, fontSize: 11 },
    },
    bar: { itemStyle: { borderRadius: [3, 3, 0, 0] }, barMaxWidth: 36 },
    line: { symbol: "circle", symbolSize: 5, lineStyle: { width: 2 } },
    visualMap: { color: [cssColor("accent"), cssColor("surface-2")] },
  });
  return name;
}

// ECharts 6 mặc định đặt legend ở đáy (đè nhãn trục X) — đưa lên đầu, cuộn ngang nếu dài.
function withDefaults(option: EChartsOption): EChartsOption {
  const hasTitle = Boolean(option.title);
  const legend =
    option.legend && !Array.isArray(option.legend)
      ? { type: "scroll", top: hasTitle ? 28 : 0, left: "center", ...option.legend }
      : option.legend;
  return {
    animationDuration: 700,
    animationEasing: "cubicOut",
    grid: {
      left: 8,
      right: 12,
      top: hasTitle ? 66 : 40,
      bottom: 8,
      containLabel: true,
    },
    ...option,
    ...(legend ? { legend } : {}),
  } as EChartsOption;
}

export function Chart({
  option,
  height = 280,
}: {
  option: EChartsOption;
  height?: number;
}) {
  const theme = useTheme();
  const ref = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const optionRef = useRef(option);

  // Khởi tạo lại khi đổi theme (ECharts không đổi theme tại chỗ được).
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const chart = echarts.init(el, ensureTheme(theme), { renderer: "canvas" });
    chartRef.current = chart;
    chart.setOption(withDefaults(optionRef.current), { notMerge: true });
    const ro = new ResizeObserver(() => chart.resize());
    ro.observe(el);
    return () => {
      ro.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, [theme]);

  useEffect(() => {
    optionRef.current = option;
    chartRef.current?.setOption(withDefaults(option), { notMerge: true });
  }, [option]);

  return <div ref={ref} style={{ width: "100%", height }} />;
}
