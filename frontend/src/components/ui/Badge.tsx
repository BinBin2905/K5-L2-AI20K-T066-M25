// Badge cho warnings — thêm "Cách xử lý" từ glossary nếu biết mã.
import React from "react";
import type { Warning } from "../../api/schema";
import { WARNING_HINTS, type WarningKey } from "../../content/glossary";

export function Badge({
  children,
  tone = "muted",
  title,
}: {
  children: React.ReactNode;
  tone?: "muted" | "ok" | "warn" | "danger" | "accent";
  title?: string;
}) {
  const tones: Record<string, string> = {
    muted: "bg-surface-2 text-muted border-border",
    ok: "bg-[#0b2a1a] text-ok border-[#175327]",
    warn: "bg-[#2a2007] text-warn border-[#4a3a10]",
    danger: "bg-[#2a0c0c] text-danger border-[#4a1414]",
    accent: "bg-[#0b203a] text-accent border-[#153a66]",
  };
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs rounded border ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function WarningBadges({
  warnings,
}: {
  warnings: Warning[] | undefined;
}) {
  if (!warnings || warnings.length === 0) return null;
  return (
    <ul className="space-y-1">
      {warnings.map((w) => {
        const hint = WARNING_HINTS[w.code as WarningKey];
        return (
          <li
            key={w.code}
            className="text-[11px] flex flex-wrap items-center gap-1"
          >
            <Badge tone="warn" title={w.message}>
              {w.code}
            </Badge>
            <span className="text-muted">{w.message}</span>
            {hint && <span className="text-warn">— Cách xử lý: {hint}</span>}
          </li>
        );
      })}
    </ul>
  );
}
