// Khung gập hướng dẫn đầu trang. Nhớ trạng thái ẩn/hiện qua localStorage (try/catch).
import { useState } from "react";
import { PAGE_GUIDES } from "../../content/glossary";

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
    <div className="bg-surface border border-border rounded text-sm">
      <button
        type="button"
        onClick={toggle}
        className="w-full flex items-center justify-between px-3 py-2 text-left"
      >
        <span className="font-medium">Hướng dẫn</span>
        <span className="text-muted text-xs">{open ? "Ẩn" : "Hiện"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 space-y-1 text-xs">
          <ol className="list-decimal list-inside space-y-0.5">
            {g.steps.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ol>
          <div className="text-muted">Ví dụ: {g.example}</div>
        </div>
      )}
    </div>
  );
}
