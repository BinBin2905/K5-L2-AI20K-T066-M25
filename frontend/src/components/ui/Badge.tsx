// Badge cho warnings — thêm "Cách xử lý" từ glossary nếu biết mã.
import React from "react";
import type { Warning } from "../../api/schema";
import { WARNING_HINTS, type WarningKey } from "../../content/glossary";

export function Badge({
  children,
  tone = "muted",
  title,
  dot = false,
}: {
  children: React.ReactNode;
  tone?: "muted" | "ok" | "warn" | "danger" | "accent";
  title?: string;
  dot?: boolean;
}) {
  const tones: Record<string, string> = {
    muted: "bg-surface-3/70 text-fg-dim border-border-strong/70",
    ok: "bg-ok/10 text-ok border-ok/25",
    warn: "bg-warn/10 text-warn border-warn/25",
    danger: "bg-danger/10 text-danger border-danger/25",
    accent: "bg-accent/10 text-accent border-accent/25",
  };
  const dots: Record<string, string> = {
    muted: "bg-muted",
    ok: "bg-ok",
    warn: "bg-warn",
    danger: "bg-danger",
    accent: "bg-accent",
  };
  return (
    <span
      title={title}
      className={`inline-flex h-[22px] max-w-full items-center gap-1.5 whitespace-nowrap rounded-full border px-2 text-[11px] font-medium leading-none tabular-nums ${tones[tone]}`}
    >
      {dot && (
        <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${dots[tone]}`} />
      )}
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
    <ul className="space-y-1.5 border-t border-border pt-3">
      {warnings.map((w) => {
        const hint = WARNING_HINTS[w.code as WarningKey];
        return (
          <li
            key={w.code}
            className="flex flex-wrap items-center gap-1.5 text-[11.5px] leading-relaxed"
          >
            <Badge tone="warn" title={w.message} dot>
              {w.code}
            </Badge>
            <span className="text-fg-dim">{w.message}</span>
            {hint && <span className="text-warn/90">— Cách xử lý: {hint}</span>}
          </li>
        );
      })}
    </ul>
  );
}
