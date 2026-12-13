// Card container phẳng: viền kim loại có vệt sáng lướt qua, đầu card gồm icon · tiêu đề · mô tả và vùng thao tác.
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
    <section
      className={`metal-border rounded-xl bg-surface shadow-card ${className}`}
    >
      <span aria-hidden="true" className="metal-sheen" />
      {(title || right) && (
        <header className="flex min-h-[52px] flex-wrap items-center justify-between gap-x-3 gap-y-2 border-b border-border px-4 py-2.5">
          <div className="flex min-w-0 items-center gap-2.5">
            {icon && <Icon name={icon} size={16} className="text-muted" />}
            <div className="min-w-0">
              <h2 className="text-[13.5px] font-semibold tracking-[-0.01em] text-fg">
                {title}
              </h2>
              {subtitle && (
                <p className="mt-px truncate text-xs text-muted">{subtitle}</p>
              )}
            </div>
          </div>
          {right}
        </header>
      )}
      <div className={`p-4 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
