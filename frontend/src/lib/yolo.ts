// YOLO parse/serialize/coords. Format: class cx cy w h [conf] (giá trị chuẩn hoá 0..1).

export interface YoloBox {
  classId: number;
  cx: number;
  cy: number;
  w: number;
  h: number;
  conf?: number;
}

export interface PixelBox {
  classId: number;
  x: number;
  y: number;
  w: number;
  h: number;
  conf?: number;
}

function isNum(n: unknown): n is number {
  return typeof n === "number" && Number.isFinite(n);
}

export function parseYolo(text: string): YoloBox[] {
  const out: YoloBox[] = [];
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const parts = line.split(/\s+/);
    if (parts.length !== 5 && parts.length !== 6) continue;
    const cls = Number(parts[0]);
    const cx = Number(parts[1]);
    const cy = Number(parts[2]);
    const w = Number(parts[3]);
    const h = Number(parts[4]);
    if (!isNum(cls) || !isNum(cx) || !isNum(cy) || !isNum(w) || !isNum(h))
      continue;
    if (w <= 0 || h <= 0) continue;
    const box: YoloBox = { classId: cls, cx, cy, w, h };
    if (parts.length === 6) {
      const c = Number(parts[5]);
      if (isNum(c)) box.conf = c;
    }
    out.push(box);
  }
  return out;
}

function clamp01(v: number): number {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

export function serializeYolo(boxes: YoloBox[], digits = 6): string {
  const lines: string[] = [];
  for (const b of boxes) {
    const cx = clamp01(b.cx);
    const cy = clamp01(b.cy);
    const w = clamp01(b.w);
    const h = clamp01(b.h);
    const row = [
      String(b.classId),
      cx.toFixed(digits),
      cy.toFixed(digits),
      w.toFixed(digits),
      h.toFixed(digits),
    ];
    if (b.conf !== undefined && Number.isFinite(b.conf))
      row.push(b.conf.toFixed(digits));
    lines.push(row.join(" "));
  }
  return lines.join("\n") + (lines.length ? "\n" : "");
}

export function normToPixel(b: YoloBox, imgW: number, imgH: number): PixelBox {
  const w = b.w * imgW;
  const h = b.h * imgH;
  return {
    classId: b.classId,
    x: b.cx * imgW - w / 2,
    y: b.cy * imgH - h / 2,
    w,
    h,
    conf: b.conf,
  };
}

export function pixelToNorm(b: PixelBox, imgW: number, imgH: number): YoloBox {
  const cx = (b.x + b.w / 2) / imgW;
  const cy = (b.y + b.h / 2) / imgH;
  const w = b.w / imgW;
  const h = b.h / imgH;
  return { classId: b.classId, cx, cy, w, h, conf: b.conf };
}
