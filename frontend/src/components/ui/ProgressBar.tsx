// ProgressBar — có vạch chạy khi chưa xong.
import React from "react";

export function ProgressBar({
  percent,
  label,
}: {
  percent: number;
  label?: React.ReactNode;
}) {
  const clamped = Math.max(0, Math.min(100, percent));
  const active = clamped < 100;
  return (
    <div>
      <div
        className="h-1.5 overflow-hidden rounded-full bg-fg/[0.08]"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(clamped)}
      >
        <div
          className={`h-full rounded-full transition-[width] duration-500 ease-out-expo ${
            active ? "bg-accent animate-stripes" : "bg-ok"
          }`}
          style={{
            width: `${clamped}%`,
            backgroundImage: active
              ? "linear-gradient(135deg, rgb(var(--accent-fg) / 0.16) 25%, transparent 25%, transparent 50%, rgb(var(--accent-fg) / 0.16) 50%, rgb(var(--accent-fg) / 0.16) 75%, transparent 75%)"
              : undefined,
            backgroundSize: active ? "16px 16px" : undefined,
          }}
        />
      </div>
      {label && (
        <div className="mt-1.5 flex items-center justify-between gap-2 font-mono text-[11px] text-muted">
          <span className="truncate">{label}</span>
          <span className="shrink-0 text-fg-dim">{clamped.toFixed(0)}%</span>
        </div>
      )}
    </div>
  );
}
