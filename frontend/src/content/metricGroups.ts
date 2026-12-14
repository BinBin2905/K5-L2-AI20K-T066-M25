import type { Summary, ThresholdPoint } from "../api/schema";
import { METRIC_LABELS, type MetricKey } from "./glossary";
type Value = { label: string; value: number | string | null | undefined; delta?: string; key?: MetricKey };
type Section = { id: string; title: string; key: MetricKey; rows: (s: Summary) => Value[];
  sweep?: (keyof ThresholdPoint)[]; confusion?: boolean; classes?: boolean; warnings?: boolean };

export const METRIC_GROUPS: Section[] = [
  { id: "map", title: "mAP", key: "mAP", rows: (s) => (["mAP", "mAP_50", "mAP_75", "mAP_small", "mAP_medium", "mAP_large"] as const)
    .map((key) => ({ label: METRIC_LABELS[key], key, value: s[key], delta: key })) },
  { id: "prf", title: "Precision · Recall · F1", key: "precision",
    sweep: ["precision", "recall", "f1"], rows: (s) => [
      ...(["precision", "recall", "f1"] as const).map((key) => ({ label: METRIC_LABELS[key], key, value: s.detection_counts?.[key], delta: key })),
      { key: "best_f1_conf", label: METRIC_LABELS.best_f1_conf, value: s.best_f1_conf },
    ] },
  { id: "correction", title: "Label Corrections", key: "correction_rate", sweep: ["correction_rate"], rows: (s) => [
    { label: METRIC_LABELS.correction_rate, key: "correction_rate", value: s.correction_rate, delta: "correction_rate" },
    ...(["class_fix", "box_fix", "delete", "add"] as const).map((key) => ({ label: METRIC_LABELS[key], key, value: s.correction?.ops?.[key], delta: key })),
  ] },
  { id: "errors", title: "Confusion Matrix", key: "confusion_matrix", confusion: true, rows: (s) => [
    ...(["tp", "fp", "fn", "misclassified", "mislocalized"] as const).map((key) => ({ label: METRIC_LABELS[key], key, value: s.detection_counts?.[key], delta: key })),
    ...(["tp", "fp", "fn", "tn"] as const).map((key) => ({ label: `Ảnh · ${key.toUpperCase()}`, value: s.image_level?.[key] })),
  ] },
  { id: "speed", title: "Latency · FPS", key: "latency_p50", rows: (s) => [
    { label: "Request mean (ms)", key: "request_mean", value: s.request_latency?.mean_ms },
    { label: "Request P95 (ms)", key: "request_p95", value: s.request_latency?.p95_ms },
    { label: "Request FPS", key: "request_fps", value: s.request_latency?.fps },
    { label: "Mean latency (ms)", value: s.latency?.mean_ms },
    { label: "P50 (ms)", key: "latency_p50", value: s.latency?.median_ms, delta: "latency_ms" },
    { label: "P95 (ms)", key: "latency_p95", value: s.latency?.p95_ms },
    { label: "Min (ms)", value: s.latency?.min_ms }, { label: "Max (ms)", value: s.latency?.max_ms },
    { label: "FPS", key: "fps", value: s.latency?.fps, delta: "fps" },
    ...Object.entries(s.latency?.stages_ms ?? {}).map(([label, value]) => ({ label: `${label} (ms)`, value })),
  ] },
  { id: "classes", title: "Per-Class Metrics", key: "ap_per_class", classes: true, rows: () => [] },
  { id: "run", title: "Run Details", key: "fps", warnings: true, rows: (s) => [
    { label: "Thiết bị", value: s.device }, ...Object.entries(s.environment ?? {}).map(([label, value]) => ({ label, value })),
    { label: "Tổng ảnh", value: s.total_images }, { label: "Đã xử lý", value: s.processed_images },
    { label: "Lỗi", value: s.failed_images }, { label: "Đã đánh giá", value: s.evaluated_images },
    { label: "Thiếu GT", value: s.missing_gt_images },
    { label: "Lớp mục tiêu", value: s.target_classes?.join(", ") || null },
    { label: "Lớp thiếu trong model", value: s.missing_classes_in_model?.join(", ") || null },
  ] },
];

