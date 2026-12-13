// Tiêu đề trang gọn kiểu ứng dụng: nhãn bước · tiêu đề · mô tả ngắn, vùng thao tác bên phải.
import React from "react";

export function PageHeader({
  step,
  title,
  description,
  right,
}: {
  step?: string;
  title: string;
  description?: React.ReactNode;
  right?: React.ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4 border-b border-border pb-5">
      <div className="min-w-0">
        {step && <div className="text-xs font-medium text-muted">{step}</div>}
        <h1 className="mt-1 text-[22px] font-semibold leading-tight tracking-[-0.02em] text-fg">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 max-w-2xl text-[13px] leading-relaxed text-muted">
            {description}
          </p>
        )}
      </div>
      {right && <div className="flex flex-wrap items-center gap-2">{right}</div>}
    </header>
  );
}
