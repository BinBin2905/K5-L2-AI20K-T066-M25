// Nút ⓘ mở tooltip 3 dòng (Ý nghĩa / Cách đọc / Ví dụ). Esc đóng, aria-describedby.
import { useEffect, useId, useRef, useState } from "react";

export function InfoTip({
  meaning,
  howToRead,
  example,
  label = "Xem chú thích",
}: {
  meaning: string;
  howToRead: string;
  example: string;
  label?: string;
}) {
  const id = useId();
  const [hovered, setHovered] = useState(false);
  const [pinned, setPinned] = useState(false);
  const wrapRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setPinned(false);
        setHovered(false);
      }
    }
    function onClick(e: MouseEvent) {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setPinned(false);
      }
    }
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onClick);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onClick);
    };
  }, []);

  const visible = hovered || pinned;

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
        onBlur={() => setHovered(false)}
        onClick={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setPinned((p) => !p);
        }}
      >
        i
      </button>
      {visible && (
        <div
          id={id}
          role="tooltip"
          className="absolute left-1/2 top-full z-50 mt-2 w-72 -translate-x-1/2 animate-fade-in rounded-lg border border-border-strong bg-surface-2 p-3 text-left text-xs font-normal normal-case leading-relaxed tracking-normal text-fg shadow-pop"
        >
          <span className="absolute -top-[5px] left-1/2 h-2.5 w-2.5 -translate-x-1/2 rotate-45 border-l border-t border-border-strong bg-surface-2" />
          <dl className="relative space-y-1.5">
            <div>
              <dt className="eyebrow !text-[9.5px]">Ý nghĩa</dt>
              <dd className="text-fg">{meaning}</dd>
            </div>
            <div>
              <dt className="eyebrow !text-[9.5px]">Cách đọc</dt>
              <dd className="text-fg-dim">{howToRead}</dd>
            </div>
            <div>
              <dt className="eyebrow !text-[9.5px]">Ví dụ</dt>
              <dd className="text-fg-dim">{example}</dd>
            </div>
          </dl>
        </div>
      )}
    </span>
  );
}
