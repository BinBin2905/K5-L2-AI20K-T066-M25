// Ngăn kéo "?" ở topbar: luồng hoạt động + danh sách chỉ số đọc từ glossary.
import { Link, useLocation } from "react-router-dom";
import { useEffect, useRef } from "react";
import {
  WORKFLOW_STEPS,
  PAGE_GUIDES,
  GLOSSARY_METRICS,
  METRIC_LABELS,
  type MetricKey,
} from "../../content/glossary";
import { Icon } from "./Icon";

export function GuideDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const { pathname, search } = useLocation();
  const tab = new URLSearchParams(search).get("tab") ?? "";
  const page = pathname === "/library" && ["models", "api", "docker"].includes(tab) ? tab
    : pathname === "/reports" && tab === "jobs" ? tab : pathname.slice(1) || "overview";
  const guide = Object.entries(PAGE_GUIDES).find(([id]) => id === page)?.[1];
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = dialog.current;
    if (!open || !node) return;
    node.showModal();
    return () => node.close();
  }, [open]);

  if (!open) return null;
  const keys = Object.keys(GLOSSARY_METRICS) as MetricKey[];

  return (
    <dialog ref={dialog} onCancel={onClose} onClick={e => { if (e.target === e.currentTarget) onClose(); }}
      className="fixed inset-0 m-0 h-dvh max-h-none w-full max-w-none bg-transparent p-0 text-fg backdrop:bg-black/55 backdrop:backdrop-blur-[2px]"
        aria-label="Hướng dẫn"
    >
      <aside className="ml-auto h-full w-full max-w-md overflow-auto overscroll-contain border-l border-border-strong bg-surface shadow-pop motion-safe:animate-slide-in-right">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-border bg-surface/90 px-5 py-4 backdrop-blur">
          <div>
            <div className="eyebrow">Tài liệu</div>
            <h3 className="mt-0.5 text-[15px] font-semibold">Hướng dẫn</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng hướng dẫn"
            className="grid h-8 w-8 place-items-center rounded-md text-muted transition-colors hover:bg-surface-3 hover:text-fg"
          >
            <Icon name="x" size={16} />
          </button>
        </header>

        {guide && <section className="border-b border-border p-5 text-[13px]">
          <h4 className="mb-3 font-semibold">Hướng dẫn nhanh · {guide.title}</h4>
          <ol className="list-decimal space-y-2 pl-4">{guide.steps.map(step => <li key={step}>{step}</li>)}</ol>
          <p className="mt-3 text-muted">{guide.example}</p>
        </section>}
        <section className="px-5 pb-2 pt-5">
          <Link className="mb-4 inline-block font-medium text-accent" onClick={onClose}
            to={"/docs?tab=" + (tab === "api" || tab === "docker" ? tab : "images")}>Xem sơ đồ Workflow</Link>
          <h4 className="eyebrow mb-3">Luồng hoạt động</h4>
          <ol className="relative space-y-4 border-l border-border pl-5">
            {WORKFLOW_STEPS.map((s, i) => (
              <li key={i} className="relative text-[13px]">
                <span className="absolute -left-[31px] top-0 grid h-5 w-5 place-items-center rounded-full border border-border-strong bg-surface-2 font-mono text-[10px] text-fg-dim">
                  {i + 1}
                </span>
                <div className="font-medium text-fg">{s.label}</div>
                <div className="mt-0.5 leading-relaxed text-fg-dim">
                  {s.detail}
                </div>
                {s.example && (
                  <div className="mt-1 text-xs text-muted">
                    Ví dụ: {s.example}
                  </div>
                )}
              </li>
            ))}
          </ol>
        </section>

        <section className="space-y-2 p-5">
          <h4 className="eyebrow mb-3">Chỉ số</h4>
          <dl className="space-y-2">
            {keys.map((k) => {
              const e = GLOSSARY_METRICS[k];
              return (
                <div
                  key={k}
                  className="rounded-lg border border-border bg-surface-2/50 p-3 text-xs leading-relaxed transition-colors hover:border-border-strong"
                >
                  <dt className="mb-1.5 font-mono text-[12px] font-medium text-accent">
                    {METRIC_LABELS[k]}
                  </dt>
                  <dd className="text-fg-dim">
                    <span className="text-muted">Ý nghĩa · </span>
                    {e.meaning}
                  </dd>
                  <dd className="text-fg-dim">
                    <span className="text-muted">Cách đọc · </span>
                    {e.howToRead}
                  </dd>
                  <dd className="text-fg-dim">
                    <span className="text-muted">Ví dụ · </span>
                    {e.example}
                  </dd>
                </div>
              );
            })}
          </dl>
        </section>
      </aside>
    </dialog>
  );
}
