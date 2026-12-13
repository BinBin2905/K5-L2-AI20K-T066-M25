// Chọn giao diện: các bộ màu tối/sáng, lưu tự động. Nút dạng hàng menu trong sidebar.
import { useEffect, useRef, useState } from "react";
import { THEMES, setTheme, useTheme, type ThemeId } from "../../lib/theme";
import { Icon } from "./Icon";

function Swatch({ id }: { id: ThemeId }) {
  const t = THEMES.find((x) => x.id === id) ?? THEMES[0];
  return (
    <span
      className="relative flex h-6 w-9 shrink-0 items-end gap-0.5 overflow-hidden rounded-md p-1 ring-1 ring-inset ring-fg/10"
      style={{ background: t.swatch.bg }}
    >
      <span
        className="absolute inset-x-1 top-1 h-1.5 rounded-sm"
        style={{ background: t.swatch.surface }}
      />
      {[t.swatch.a1, t.swatch.a2, t.swatch.a3].map((c) => (
        <span key={c} className="h-1.5 w-1.5 rounded-full" style={{ background: c }} />
      ))}
    </span>
  );
}

export function ThemePicker({
  collapsed = false,
  placement = "right",
}: {
  collapsed?: boolean;
  /** right: mở sang phải sidebar · up: mở lên trên (ngăn kéo mobile) */
  placement?: "right" | "up";
}) {
  const theme = useTheme();
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const active = THEMES.find((t) => t.id === theme) ?? THEMES[0];

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    function onDown(e: MouseEvent) {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node))
        setOpen(false);
    }
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onDown);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  const pos =
    placement === "right"
      ? "bottom-0 left-full ml-2"
      : "bottom-full left-0 mb-2";

  return (
    <div ref={wrapRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="menu"
        aria-expanded={open}
        title={collapsed ? `Giao diện · ${active.name}` : "Đổi giao diện"}
        className={`flex h-8 w-full items-center gap-2.5 rounded-lg text-[13px] transition-colors duration-150 ${
          collapsed ? "justify-center" : "px-2.5"
        } ${open ? "bg-fg/[0.07] text-fg" : "text-fg-dim hover:bg-fg/[0.05] hover:text-fg"}`}
      >
        <Icon name="palette" size={16} className="text-muted" />
        {!collapsed && (
          <>
            <span className="flex-1 truncate text-left">Giao diện</span>
            <span className="truncate text-xs text-muted">{active.name}</span>
          </>
        )}
      </button>

      {open && (
        <div
          role="menu"
          aria-label="Chọn giao diện"
          className={`absolute z-50 max-h-[calc(100vh-5rem)] w-[min(520px,calc(100vw-2rem))] overflow-auto rounded-xl border border-border bg-surface p-1.5 shadow-pop animate-pop-in ${pos}`}
        >
          <div className="flex items-center justify-between px-2 pb-1.5 pt-1">
            <span className="text-xs font-semibold text-fg">Giao diện</span>
            <span className="text-[11px] text-muted">Tự lưu lựa chọn</span>
          </div>
          <div className="grid gap-1.5 sm:grid-cols-2">
            {(["dark", "light"] as const).map((mode) => (
              <div key={mode}>
                <div className="px-2 pb-1 pt-1.5 eyebrow">
                  {mode === "dark" ? "Tối" : "Sáng"}
                </div>
                {THEMES.filter((t) => t.mode === mode).map((t) => {
                  const isActive = t.id === theme;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      role="menuitemradio"
                      aria-checked={isActive}
                      onClick={() => setTheme(t.id)}
                      className={`flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-left transition-colors duration-150 ${
                        isActive ? "bg-fg/[0.07]" : "hover:bg-fg/[0.04]"
                      }`}
                    >
                      <Swatch id={t.id} />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[13px] text-fg">
                          {t.name}
                        </span>
                        <span className="block truncate text-[11px] text-muted">
                          {t.hint}
                        </span>
                      </span>
                      {isActive && (
                        <Icon name="check" size={14} strokeWidth={2.4} className="text-accent" />
                      )}
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
