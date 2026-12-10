// Ngăn kéo "?" ở topbar: luồng hoạt động + danh sách chỉ số đọc từ glossary.
import { useEffect } from "react";
import {
  WORKFLOW_STEPS,
  GLOSSARY_METRICS,
  METRIC_LABELS,
  type MetricKey,
} from "../../content/glossary";

export function GuideDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    if (open) window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  const keys = Object.keys(GLOSSARY_METRICS) as MetricKey[];

  return (
    <div className="fixed inset-0 z-50 flex">
      <div className="flex-1 bg-black/50" onClick={onClose} />
      <aside className="w-full max-w-md bg-surface border-l border-border h-full overflow-auto">
        <header className="flex items-center justify-between px-4 py-3 border-b border-border sticky top-0 bg-surface z-10">
          <h3 className="font-semibold text-sm">Hướng dẫn</h3>
          <button
            onClick={onClose}
            className="text-muted hover:text-fg text-lg leading-none"
          >
            ×
          </button>
        </header>
        <section className="p-4 space-y-2">
          <h4 className="text-xs uppercase text-muted">Luồng hoạt động</h4>
          <ol className="list-decimal list-inside text-xs space-y-1">
            {WORKFLOW_STEPS.map((s, i) => (
              <li key={i}>
                <span className="font-medium">{s.label}:</span> {s.detail}
                {s.example && (
                  <div className="text-muted">Ví dụ: {s.example}</div>
                )}
              </li>
            ))}
          </ol>
        </section>
        <section className="p-4 space-y-2">
          <h4 className="text-xs uppercase text-muted">Chỉ số</h4>
          <dl className="space-y-2 text-xs">
            {keys.map((k) => {
              const e = GLOSSARY_METRICS[k];
              return (
                <div key={k} className="border border-border rounded p-2">
                  <dt className="font-mono text-accent">{METRIC_LABELS[k]}</dt>
                  <dd className="text-muted">Ý nghĩa: {e.meaning}</dd>
                  <dd className="text-muted">Cách đọc: {e.howToRead}</dd>
                  <dd className="text-muted">Ví dụ: {e.example}</dd>
                </div>
              );
            })}
          </dl>
        </section>
      </aside>
    </div>
  );
}
