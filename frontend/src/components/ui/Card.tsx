// Card container với title tuỳ chọn. `tone` tô màu viền/đầu card theo 3 màu nhấn của theme.
import React from "react";
import { Icon, type IconName } from "./Icon";

export type CardTone = "accent" | "accent-2" | "accent-3" | "neutral";

// Class viết đầy đủ để Tailwind quét được.
const TONES: Record<
  CardTone,
  { ring: string; line: string; wash: string; tile: string }
> = {
  accent: {
    ring: "border-accent/30 hover:border-accent/45",
    line: "via-accent",
    wash: "from-accent/[0.11]",
    tile: "border-accent/40 bg-accent/15 text-accent",
  },
  "accent-2": {
    ring: "border-accent-2/30 hover:border-accent-2/45",
    line: "via-accent-2",
    wash: "from-accent-2/[0.11]",
    tile: "border-accent-2/40 bg-accent-2/15 text-accent-2",
  },
  "accent-3": {
    ring: "border-accent-3/30 hover:border-accent-3/45",
    line: "via-accent-3",
    wash: "from-accent-3/[0.11]",
    tile: "border-accent-3/40 bg-accent-3/15 text-accent-3",
  },
  neutral: {
    ring: "border-border hover:border-border-strong",
    line: "",
    wash: "",
    tile: "border-border bg-surface-2 text-fg-dim",
  },
};

export function Card({
  title,
  right,
  children,
  className = "",
  icon,
  subtitle,
  bodyClassName = "",
  tone = "neutral",
}: {
  title?: React.ReactNode;
  right?: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
  icon?: IconName;
  subtitle?: React.ReactNode;
  bodyClassName?: string;
  tone?: CardTone;
}) {
  const t = TONES[tone];
  return (
    <section
      className={`relative rounded-xl border bg-surface shadow-card transition-colors duration-300 ${t.ring} ${className}`}
    >
      {t.line && (
        <span
          className={`pointer-events-none absolute inset-x-6 -top-px h-px bg-gradient-to-r from-transparent to-transparent ${t.line}`}
        />
      )}
      {(title || right) && (
        <header
          className={`flex min-h-[52px] flex-wrap items-center justify-between gap-3 rounded-t-xl border-b border-border px-5 py-3 ${
            t.wash ? `bg-gradient-to-b to-transparent ${t.wash}` : ""
          }`}
        >
          <div className="flex min-w-0 items-center gap-2.5">
            {icon && (
              <span
                className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg border ${t.tile}`}
              >
                <Icon name={icon} size={15} />
              </span>
            )}
            <div className="min-w-0">
              <h2 className="text-[13.5px] font-semibold tracking-[-0.005em] text-fg">
                {title}
              </h2>
              {subtitle && (
                <p className="mt-0.5 truncate text-xs text-muted">{subtitle}</p>
              )}
            </div>
          </div>
          {right}
        </header>
      )}
      <div className={`p-5 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
