import type { ReactNode } from "react";

export function PageHeader({ title, description, right }: {
  title: string;
  description?: ReactNode;
  right?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 className="text-[26px] font-semibold tracking-tight">{title}</h1>
        {description && <p className="mt-1.5 text-[13px] leading-relaxed text-muted">{description}</p>}
      </div>
      {right}
    </header>
  );
}
