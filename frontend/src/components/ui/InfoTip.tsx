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
        className="text-muted hover:text-accent text-[11px] leading-none w-4 h-4 rounded-full border border-border inline-flex items-center justify-center"
        onFocus={() => setHovered(true)}
        onBlur={() => setHovered(false)}
        onClick={(e) => {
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
          className="absolute z-50 top-full left-1/2 -translate-x-1/2 mt-1 w-64 bg-surface border border-border rounded shadow text-[11px] p-2 space-y-1"
        >
          <div>
            <span className="text-muted">Ý nghĩa: </span>
            {meaning}
          </div>
          <div>
            <span className="text-muted">Cách đọc: </span>
            {howToRead}
          </div>
          <div>
            <span className="text-muted">Ví dụ: </span>
            {example}
          </div>
        </div>
      )}
    </span>
  );
}
