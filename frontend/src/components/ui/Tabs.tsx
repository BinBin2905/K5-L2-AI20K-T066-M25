import { useId, type ReactNode } from "react";

export function Tabs({ items, value, select, children, label }: {
  items: { id: string; label: ReactNode }[];
  value: string;
  select: (id: string) => void;
  children: ReactNode;
  label: string;
}) {
  const base = useId();
  return <>
    <div role="tablist" aria-label={label} className="mb-4 flex flex-wrap gap-1">
      {items.map((item, index) => <button key={item.id} type="button" role="tab"
        id={`${base}-${item.id}`} aria-controls={`${base}-panel`}
        aria-selected={value === item.id} tabIndex={value === item.id ? 0 : -1}
        className={`rounded border border-border px-3 py-2 text-sm ${value === item.id ? "bg-surface-3 text-fg" : "text-muted"}`}
        onClick={() => select(item.id)}
        onKeyDown={(event) => {
          const next = event.key === "Home" ? 0 : event.key === "End" ? items.length - 1
            : event.key === "ArrowRight" ? (index + 1) % items.length
            : event.key === "ArrowLeft" ? (index + items.length - 1) % items.length : null;
          if (next === null) return;
          event.preventDefault();
          select(items[next].id);
          document.getElementById(`${base}-${items[next].id}`)?.focus();
        }}>{item.label}</button>)}
    </div>
    <div role="tabpanel" tabIndex={0} id={`${base}-panel`} aria-labelledby={`${base}-${value}`}>{children}</div>
  </>;
}
