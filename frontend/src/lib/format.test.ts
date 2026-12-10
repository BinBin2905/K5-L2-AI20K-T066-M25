// Test format helpers.
import { describe, it, expect } from "vitest";
import { fmt, fmtPct, fmtDelta, DASH } from "./format";

describe("format", () => {
  it("null → dash", () => {
    expect(fmt(null)).toBe(DASH);
    expect(fmt(undefined)).toBe(DASH);
    expect(fmtPct(null)).toBe(DASH);
    expect(fmtDelta(null)).toBe(DASH);
  });
  it("NaN → dash", () => {
    expect(fmt(Number.NaN)).toBe(DASH);
  });
  it("number formats", () => {
    expect(fmt(0.123456, 3)).toBe("0.123");
    expect(fmtPct(0.5)).toBe("50.0%");
    expect(fmtDelta(-0.01, 2)).toBe("-0.01");
    expect(fmtDelta(0.01, 2)).toBe("+0.01");
  });
});
