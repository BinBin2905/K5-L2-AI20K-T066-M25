import type { MetricJob } from "../components/MetricTabs";
import { METRIC_GROUPS } from "../content/metricGroups";

export type CsvRow = (string | number | null | undefined)[];

function field(value: CsvRow[number]) {
  if (typeof value !== "string") return value ?? "";
  // Excel can interpret user-provided names as formulas.
  const safe = /^\s*[=+@-]/.test(value) ? "'" + value : value;
  return '"' + safe.replaceAll('"', '""') + '"';
}

export function csv(rows: CsvRow[]) {
  return "\uFEFF" + rows.map(row => row.map(field).join(",")).join("\r\n");
}

export function classLabel(key: string) {
  switch (key) {
    case "precision": return "Precision";
    case "recall": return "Recall";
    case "num_gt": return "GT count";
    default: return key.toUpperCase();
  }
}

export const classKeys = ["AP", "AP50", "AP75", "num_gt", "tp", "fp", "fn", "precision", "recall", "f1"] as const;

export function metricRows(jobs: MetricJob[]) {
  const rows: CsvRow[] = [["Job ID", "Series", "Slot", "Model", "Nhóm", "Chi tiết", "Chỉ số", "Giá trị", "Chênh lệch"]];
  for (const { job_id, seriesLabel, slot, model, summary, delta, warnings } of jobs) {
    const id = [job_id, seriesLabel, slot, model ?? summary.model];
    for (const group of METRIC_GROUPS) {
      for (const { label, value, delta: key } of group.rows(summary)) {
        if (value != null) rows.push([...id, group.title, "", label, value, key ? delta?.[key] : null]);
      }
    }
    for (const [name, item] of Object.entries(summary.per_class ?? {})) {
      for (const key of classKeys) {
        if (item?.[key] != null) rows.push([...id, "Per-Class Metrics", name, classLabel(key), item[key], null]);
      }
    }
    for (const point of summary.threshold_sweep ?? []) {
      for (const [key, value] of Object.entries(point)) {
        if (key !== "conf" && value != null) rows.push([...id, "Confidence threshold (conf)", point.conf, key === "correction_rate" ? "Correction rate" : classLabel(key), value, null]);
      }
    }
    const cm = summary.confusion_matrix;
    if (cm) cm.matrix.forEach((row, i) => row.forEach((value, j) =>
      rows.push([...id, "Confusion Matrix (GT → Prediction)", cm.labels[i], cm.labels[j], value, null])));
    for (const warning of warnings ?? []) rows.push([...id, "Cảnh báo", "", warning.code, warning.message, null]);
  }
  return rows;
}
