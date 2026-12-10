// ProgressBar.
import React from "react";

export function ProgressBar({
  percent,
  label,
}: {
  percent: number;
  label?: React.ReactNode;
}) {
  const clamped = Math.max(0, Math.min(100, percent));
  return (
    <div>
      <div className="h-2 bg-surface-2 rounded overflow-hidden">
        <div
          className="h-full bg-accent transition-all"
          style={{ width: `${clamped}%` }}
        />
      </div>
      {label && <div className="mt-1 text-xs text-muted">{label}</div>}
    </div>
  );
}
