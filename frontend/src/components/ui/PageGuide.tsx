// Khung gập hướng dẫn đầu trang. Nhớ trạng thái ẩn/hiện qua localStorage (try/catch).
import { useState } from "react";
import { PAGE_GUIDES } from "../../content/glossary";
import { Icon } from "./Icon";

const KEY_PREFIX = "pageguide:hidden:";

export function PageGuide({ pageId }: { pageId: keyof typeof PAGE_GUIDES }) {
  const [open, setOpen] = useState(() => {
    try {
      return window.localStorage.getItem(KEY_PREFIX + pageId) !== "1";
    } catch {
      return true;
    }
  });

  function toggle() {
    const next = !open;
    setOpen(next);
    try {
      window.localStorage.setItem(KEY_PREFIX + pageId, next ? "0" : "1");
    } catch {
      /* noop */
    }
  }

  const g = PAGE_GUIDES[pageId];

  return (
    <div className="overflow-hidden rounded-[22px] border border-border/80 bg-surface/80">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        className="group flex w-full items-center justify-between gap-3 px-5 py-3 text-left transition-colors duration-300 hover:bg-fg/[0.03]"
      >
        <span className="flex items-center gap-2 text-[13px] font-medium text-fg-dim">
          <Icon name="info" size={15} className="text-accent-2" />
          Hướng dẫn nhanh
          <span className="font-mono text-[11px] font-normal text-muted">
            · {g.steps.length} bước
          </span>
        </span>
        <span className="flex items-center gap-1 text-xs text-muted transition-colors group-hover:text-fg-dim">
          {open ? "Ẩn" : "Hiện"}
          <Icon
            name="chevron-down"
            size={14}
            className={`transition-transform duration-300 ease-out-expo ${open ? "rotate-180" : ""}`}
          />
        </span>
      </button>
      <div
        className={`grid transition-[grid-template-rows] duration-300 ease-out-expo ${
          open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"
        }`}
      >
        <div className="min-h-0 overflow-hidden">
          <div className="border-t border-border/70 px-5 pb-5 pt-4">
            <ol className="grid gap-x-6 gap-y-2 sm:grid-cols-2 xl:grid-cols-4">
              {g.steps.map((s, i) => (
                <li key={i} className="flex gap-2.5 text-[13px] leading-snug">
                  <span className="mt-px grid h-5 w-5 shrink-0 place-items-center rounded-full border border-fg/15 bg-fg/[0.04] font-mono text-[10.5px] text-fg-dim">
                    {i + 1}
                  </span>
                  <span className="text-fg-dim">{s}</span>
                </li>
              ))}
            </ol>
            <div className="mt-3 flex items-center gap-2 text-xs text-muted">
              <span className="eyebrow">Ví dụ</span>
              <span className="text-fg-dim">{g.example}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
