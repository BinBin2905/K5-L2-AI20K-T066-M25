// Màu delta theo higherIsBetter trong glossary.
import { GLOSSARY_METRICS, type MetricKey } from "../content/glossary";

export function deltaClassFor(
  key: MetricKey,
  value: number | null | undefined,
): string {
  if (value === null || value === undefined || Number.isNaN(value))
    return "text-muted";
  const e = GLOSSARY_METRICS[key];
  if (!e || e.higherIsBetter === null) return "text-fg";
  if (value === 0) return "text-muted";
  const good = e.higherIsBetter === "high" ? value > 0 : value < 0;
  return good ? "text-ok" : "text-danger";
}

export function deltaKeyFor(deltaKey: string): MetricKey | null {
  switch (deltaKey) {
    case "mAP":
      return "mAP";
    case "mAP_50":
      return "mAP_50";
    case "mAP_75":
      return "mAP_75";
    case "correction_rate":
      return "correction_rate";
    case "latency_ms":
      return "latency_p50";
    default:
      return null;
  }
}
