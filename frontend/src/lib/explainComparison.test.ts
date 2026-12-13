import { expect, it } from "vitest";
import type { Summary } from "../api/schema";
import { explainComparison } from "./explainComparison";

const base: Summary = {
  model: "A", device: "cpu", framework: "custom", total_images: 1, processed_images: 1,
  evaluated_images: 1, missing_gt_images: 0, failed_images: 0,
  detection_counts: { num_gt: 5, num_pred: 5, tp: 5, fp: 0, fn: 0, mislocalized: 0, misclassified: 0 },
  confusion_matrix: { labels: ["car","bike","background"], bg_index: 2, matrix: [[3,0,0],[0,2,0],[0,0,0]] },
};
const other: Summary = {
  ...base, model: "B",
  detection_counts: { ...base.detection_counts!, tp: 2, mislocalized: 1, misclassified: 2 },
  confusion_matrix: { labels: ["bike","car","background"], bg_index: 2, matrix: [[1,0,1],[2,1,0],[1,0,0]] },
};

it("aligns labels, separates class confusion from two background entries for one localization", () => {
  const info = explainComparison(base, other);
  expect(info.total).toBe(3);
  expect(info.cells?.[0]).toMatchObject({ label: "car → bike", delta: 2 });
  expect(info.advice?.[0]).toContain("ánh xạ");
  expect(explainComparison(other, base).total).toBe(-3);
  expect(explainComparison(base, base).cells).toEqual([]);
});

it("distinguishes a miss and a surplus prediction from a single shifted box", () => {
  const split = { ...other, detection_counts: { ...other.detection_counts!, mislocalized: 0, fp: 1, fn: 1 } };
  const info = explainComparison(other, split);
  expect(info.total).toBe(1);
  expect(info.cells).toEqual([]);
  expect(info.advice).toEqual(expect.arrayContaining([
    expect.stringContaining("Bỏ sót tăng"), expect.stringContaining("Báo dư tăng"),
    expect.stringContaining("lệch khung (giảm 1"),
  ]));
});

it("does not diagnose missing or incomparable data", () => {
  for (const job of [
    { ...base, failed_images: 1 }, { ...base, confusion_matrix: null },
    { ...base, detection_counts: { ...base.detection_counts!, num_gt: 0 } },
    ...[{ labels: ["car","car","background"] }, { labels: ["dog","car","background"] },
        { matrix: [[0]] }, { matrix: [[4,0,0],[0,1,0],[0,0,0]] }]
      .map(patch => ({ ...base, confusion_matrix: { ...base.confusion_matrix!, ...patch } })),
  ]) expect(explainComparison(base, job).reason).toBeTruthy();
});

it("suggests fewer predictions only if the sweep preserves recall and reduces corrections", () => {
  const model = { ...other, correction_rate: 0.8, detection_counts: {
    ...other.detection_counts!, fp: 1, num_pred: 6, recall: 0.4 },
    threshold_sweep: [
      { conf: 0.4, num_pred: 5, recall: 0.4, correction_rate: 0.6 },
      { conf: 0.8, num_pred: 3, recall: 0.2, correction_rate: 0.4 },
    ] };
  const text = explainComparison(other, model).advice?.join(" ");
  expect(text).toContain("confidence 0.4");
  expect(text).not.toContain("confidence 0.8");
});
