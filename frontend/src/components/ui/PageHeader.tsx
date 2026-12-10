// Tiêu đề trang thống nhất: nhãn bước + tên trang + mô tả ngắn.
import React from "react";
import { Icon, type IconName } from "./Icon";

export function PageHeader({
  step,
  icon,
  title,
  description,
  right,
}: {
  step?: string;
  icon: IconName;
  title: string;
  description?: React.ReactNode;
  right?: React.ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4 pb-1">
      <div className="flex min-w-0 items-start gap-3.5">
        <span className="mt-0.5 grid h-11 w-11 shrink-0 place-items-center rounded-xl border border-border-strong bg-gradient-to-b from-surface-3 to-surface-2 text-accent shadow-card">
          <Icon name={icon} size={20} />
        </span>
        <div className="min-w-0">
          {step && <div className="eyebrow mb-1">{step}</div>}
          <h1 className="text-[22px] font-semibold leading-tight tracking-[-0.02em] text-fg">
            {title}
          </h1>
          {description && (
            <p className="mt-1 max-w-2xl text-[13px] leading-relaxed text-muted">
              {description}
            </p>
          )}
        </div>
      </div>
      {right && <div className="flex items-center gap-2">{right}</div>}
    </header>
  );
}
