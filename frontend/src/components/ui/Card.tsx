import React from "react";
import { Icon, type IconName } from "./Icon";

export function Card({
  title,
  right,
  children,
  className = "",
  icon,
  subtitle,
  bodyClassName = "",
}: {
  title?: React.ReactNode;
  right?: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
  icon?: IconName;
  subtitle?: React.ReactNode;
  bodyClassName?: string;
}) {
  return (
    <section className={`min-w-0 rounded-xl border border-border bg-surface shadow-card ${className}`}>
      {(title || right) && (
        <header className="flex min-h-14 flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-3">
          <div className="flex min-w-0 items-center gap-2.5">
            {icon && <Icon name={icon} size={16} className="shrink-0 text-muted" />}
            <div className="min-w-0">
              <h2 className="text-[15px] font-semibold tracking-tight">{title}</h2>
              {subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}
            </div>
          </div>
          {right}
        </header>
      )}
      <div className={`p-5 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
