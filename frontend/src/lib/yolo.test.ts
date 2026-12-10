// Test parse/serialize/coords của yolo.ts.
import { describe, it, expect } from "vitest";
import { parseYolo, serializeYolo, normToPixel, pixelToNorm } from "./yolo";

describe("parseYolo", () => {
  it("parses 5 columns", () => {
    expect(parseYolo("0 0.5 0.5 0.2 0.3")).toEqual([
      { classId: 0, cx: 0.5, cy: 0.5, w: 0.2, h: 0.3 },
    ]);
  });
  it("parses 6 columns with conf", () => {
    const b = parseYolo("2 0.1 0.2 0.3 0.4 0.87");
    expect(b[0]).toEqual({
      classId: 2,
      cx: 0.1,
      cy: 0.2,
      w: 0.3,
      h: 0.4,
      conf: 0.87,
    });
  });
  it("skips invalid lines", () => {
    const text = "garbage\n0 0.5 0.5 0.2 0.3\n0.5 0.5\n-1 bad 0.1 0.2 0.3";
    expect(parseYolo(text)).toHaveLength(1);
  });
});

describe("serializeYolo", () => {
  it("clamps to [0,1]", () => {
    const out = serializeYolo([
      { classId: 1, cx: 1.5, cy: -0.1, w: 2, h: 0.0000001 },
    ]);
    const [cx, cy, w] = out.trim().split(" ").slice(1, 4).map(Number);
    expect(cx).toBeLessThanOrEqual(1);
    expect(cy).toBeGreaterThanOrEqual(0);
    expect(w).toBeLessThanOrEqual(1);
  });
});

describe("coord round-trip", () => {
  it("normToPixel → pixelToNorm ≈ identity", () => {
    const b = { classId: 3, cx: 0.4, cy: 0.5, w: 0.2, h: 0.1 };
    const px = normToPixel(b, 1280, 720);
    const back = pixelToNorm(px, 1280, 720);
    expect(back.classId).toBe(b.classId);
    expect(back.cx).toBeCloseTo(b.cx, 8);
    expect(back.cy).toBeCloseTo(b.cy, 8);
    expect(back.w).toBeCloseTo(b.w, 8);
    expect(back.h).toBeCloseTo(b.h, 8);
  });
});
