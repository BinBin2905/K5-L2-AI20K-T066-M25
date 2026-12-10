// Định dạng số liệu — null → "–".
export const DASH = "–";

export function fmt(v: number | string | null | undefined, digits = 4): string {
  if (v === null || v === undefined) return DASH;
  if (typeof v === "string") return v.length ? v : DASH;
  if (Number.isNaN(v)) return DASH;
  if (!Number.isFinite(v)) return DASH;
  return v.toFixed(digits);
}

export function fmtInt(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return DASH;
  return String(Math.round(v));
}

export function fmtPct(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined || Number.isNaN(v)) return DASH;
  return `${(v * 100).toFixed(digits)}%`;
}

export function fmtDelta(v: number | null | undefined, digits = 4): string {
  if (v === null || v === undefined || Number.isNaN(v)) return DASH;
  const s = v >= 0 ? "+" : "";
  return `${s}${v.toFixed(digits)}`;
}

export function shortSha(v: string | null | undefined, len = 10): string {
  if (!v) return DASH;
  return v.length <= len ? v : `${v.slice(0, len)}…`;
}

export function fmtTime(v: string | null | undefined): string {
  if (!v) return DASH;
  try {
    return new Date(v).toLocaleString();
  } catch {
    return v;
  }
}
