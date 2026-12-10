// Test glossary: đủ 3 trường, đúng giới hạn độ dài; MetricKey dùng trong code đều có trong glossary.
import { describe, it, expect } from "vitest";
import { GLOSSARY_METRICS, METRIC_LABELS, type MetricKey } from "./glossary";

describe("glossary metrics", () => {
  it("mỗi metric có đủ meaning/howToRead/example, đúng giới hạn độ dài", () => {
    for (const k of Object.keys(GLOSSARY_METRICS) as MetricKey[]) {
      const e = GLOSSARY_METRICS[k];
      expect(e.meaning.length, `${k}.meaning`).toBeGreaterThan(0);
      expect(e.meaning.length, `${k}.meaning <= 100`).toBeLessThanOrEqual(100);
      expect(e.howToRead.length, `${k}.howToRead`).toBeGreaterThan(0);
      expect(e.howToRead.length, `${k}.howToRead <= 60`).toBeLessThanOrEqual(
        60,
      );
      expect(e.example.length, `${k}.example`).toBeGreaterThan(0);
      expect(e.example.length, `${k}.example <= 60`).toBeLessThanOrEqual(60);
    }
  });

  it("mỗi MetricKey có label hiển thị", () => {
    for (const k of Object.keys(GLOSSARY_METRICS) as MetricKey[]) {
      expect(METRIC_LABELS[k], `label for ${k}`).toBeTruthy();
    }
  });
});
