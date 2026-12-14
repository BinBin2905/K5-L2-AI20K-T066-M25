import { expect, it } from "vitest";
import { csv, metricRows } from "./csv";

it("exports UTF-8 CSV, escapes labels and keeps signed numbers numeric", () => {
  expect(csv([['Ảnh, "A"\nB', null, 0], [" =SUM(1)", -2, undefined]]))
    .toBe('\uFEFF"Ảnh, ""A""\nB",,0\r\n"\' =SUM(1)",-2,');
});

it("includes all metric tabs and deltas for the selected comparison", () => {
  const rows = metricRows([{ job_id: "a", model: "A", delta: { mAP: -0.1 }, summary: {
    model: "A", device: "cpu", framework: "custom", total_images: 1, processed_images: 1,
    evaluated_images: 1, missing_gt_images: 0, failed_images: 0, mAP: 0,
    request_latency: { mean_ms: 125, p95_ms: 125, fps: 8 },
    per_class: { car: { AP: 0.4 } }, threshold_sweep: [{ conf: 0.5, recall: 0 }],
    confusion_matrix: { labels: ["car", "bg"], bg_index: 1, matrix: [[1, 0], [0, 0]] },
  } }]).map(row => row.slice(4));
  expect(rows).toContainEqual(["mAP", "", "mAP", 0, -0.1]);
  expect(rows).toContainEqual(["Latency · FPS", "", "Request FPS", 8, null]);
  expect(rows).toContainEqual(["Per-Class Metrics", "car", "AP", 0.4, null]);
  expect(rows).toContainEqual(["Confidence threshold (conf)", 0.5, "Recall", 0, null]);
  expect(rows).toContainEqual(["Confusion Matrix (GT → Prediction)", "car", "bg", 0, null]);
});
