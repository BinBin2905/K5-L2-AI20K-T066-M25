// Card container với title tuỳ chọn. `tone` tô màu viền/đầu card theo 3 màu nhấn của theme.
// Hiệu ứng: đốm sáng theo con trỏ (spotlight) và hiện dần khi cuộn tới (reveal).
import React, { useEffect, useRef } from "react";
import { Icon, type IconName } from "./Icon";

export type CardTone = "accent" | "accent-2" | "accent-3" | "neutral";

// Class viết đầy đủ để Tailwind quét được.
const TONES: Record<
  CardTone,
  { ring: string; line: string; wash: string; tile: string }
> = {
  accent: {
    ring: "border-accent/20 hover:border-accent/35",
    line: "via-accent/70",
    wash: "from-accent/[0.06]",
    tile: "border-accent/30 bg-accent/10 text-accent",
  },
  "accent-2": {
    ring: "border-accent-2/20 hover:border-accent-2/35",
    line: "via-accent-2/70",
    wash: "from-accent-2/[0.06]",
    tile: "border-accent-2/30 bg-accent-2/10 text-accent-2",
  },
  "accent-3": {
    ring: "border-accent-3/20 hover:border-accent-3/35",
    line: "via-accent-3/70",
    wash: "from-accent-3/[0.06]",
    tile: "border-accent-3/30 bg-accent-3/10 text-accent-3",
  },
  neutral: {
    ring: "border-border/80 hover:border-border-strong",
    line: "via-fg/20",
    wash: "",
    tile: "border-fg/10 bg-fg/[0.04] text-fg-dim",
  },
};

// Card nằm dưới mép màn hình lúc mount → ẩn rồi hiện dần khi cuộn tới.
// Card đã nằm trong màn hình thì để nguyên (hiệu ứng stagger của trang lo phần xuất hiện).
function useReveal(ref: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    if (el.getBoundingClientRect().top < window.innerHeight) return;
    el.classList.add("reveal");
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          el.classList.add("reveal-in");
          io.disconnect();
        }
      },
      { rootMargin: "0px 0px -6% 0px" },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [ref]);
}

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
  const ref = useRef<HTMLElement>(null);
  useReveal(ref);

  return (
    <section
      ref={ref}
      onPointerMove={(e) => {
        const r = e.currentTarget.getBoundingClientRect();
        e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`);
        e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`);
      }}
      className={`spotlight relative rounded-[22px] border bg-surface/[0.88] shadow-card transition-[border-color,background-color] duration-500 ${t.ring} ${className}`}
    >
      <span
        className={`pointer-events-none absolute inset-x-8 -top-px h-px bg-gradient-to-r from-transparent to-transparent ${t.line}`}
      />
      {(title || right) && (
        <header
          className={`flex min-h-[60px] flex-wrap items-center justify-between gap-3 rounded-t-[22px] border-b border-border/70 px-5 py-3.5 ${
            t.wash ? `bg-gradient-to-b to-transparent ${t.wash}` : ""
          }`}
        >
          <div className="flex min-w-0 items-center gap-3">
            {icon && (
              <span
                className={`grid h-9 w-9 shrink-0 place-items-center rounded-full border ${t.tile}`}
              >
                <Icon name={icon} size={16} />
              </span>
            )}
            <div className="min-w-0">
              <h2 className="text-[14.5px] font-medium tracking-[-0.015em] text-fg">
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
