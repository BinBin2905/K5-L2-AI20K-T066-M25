// Nút ⓘ mở tooltip 3 dòng (Ý nghĩa / Cách đọc / Ví dụ). Esc đóng, aria-describedby.
import { useLayoutEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";

export function InfoTip({
  meaning,
  howToRead,
  example,
  label = "Xem chú thích",
}: {
  meaning: string;
  howToRead?: string;
  example: string;
  label?: string;
}) {
  const id = useId();
  const [hovered, setHovered] = useState(false);
  const [pinned, setPinned] = useState(false);
  const wrapRef = useRef<HTMLSpanElement>(null);

  const tip = useRef<HTMLDivElement>(null);
  const visible = hovered || pinned;
  useLayoutEffect(() => {
    if (!visible) return;
    function place() {
      const node = tip.current;
      const anchor = wrapRef.current?.getBoundingClientRect();
      if (!node || !anchor) return;
      const left = Math.min(anchor.left + anchor.width / 2 - node.offsetWidth / 2, innerWidth - node.offsetWidth - 12);
      const top = anchor.bottom + 8 + node.offsetHeight <= innerHeight - 12
        ? anchor.bottom + 8 : anchor.top - node.offsetHeight - 8;
      node.style.left = Math.max(12, left) + "px";
      node.style.top = Math.max(12, Math.min(top, innerHeight - node.offsetHeight - 12)) + "px";
    }
    place();
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setPinned(false);
        setHovered(false);
      }
    }
    function onClick(e: MouseEvent) {
      if (!wrapRef.current?.contains(e.target as Node) && !tip.current?.contains(e.target as Node)) {
        setPinned(false);
      }
    }
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onClick);
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onClick);
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [visible]);

  return (
    <span
      ref={wrapRef}
      className="relative inline-flex items-center"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        aria-describedby={visible ? id : undefined}
        aria-label={label}
        className={`inline-flex h-[15px] w-[15px] items-center justify-center rounded-full border font-mono text-[9px] font-semibold leading-none transition-colors ${
          visible
            ? "border-accent/60 bg-accent/10 text-accent"
            : "border-border-strong text-muted hover:border-accent/50 hover:text-accent"
        }`}
        onFocus={() => setHovered(true)}
        onBlur={() => { setHovered(false); setPinned(false); }}
        onClick={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setPinned((p) => !p);
        }}
      >
        i
      </button>
      {visible && createPortal(
        <div
          ref={tip}
          id={id}
          role="tooltip"
          className="fixed z-[100] max-h-[calc(100dvh-24px)] w-72 max-w-[calc(100vw-24px)] overflow-auto rounded-lg border border-border-strong bg-surface-2 p-3 text-left text-xs font-normal leading-relaxed text-fg shadow-pop"
        >
          <dl className="relative space-y-1.5">
            <div>
              <dt className="eyebrow !text-[9.5px]">Ý nghĩa</dt>
              <dd className="text-fg">{meaning}</dd>
            </div>
            {howToRead && <div>
              <dt className="eyebrow !text-[9.5px]">Cách đọc</dt>
              <dd className="text-fg-dim">{howToRead}</dd>
            </div>}
            {example !== "—" && <div>
              <dt className="eyebrow !text-[9.5px]">Ví dụ</dt>
              <dd className="text-fg-dim">{example}</dd>
            </div>}
          </dl>
        </div>, document.body
      )}
    </span>
  );
}
