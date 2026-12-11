// Nút chọn giao diện: các bộ màu tối/sáng, mỗi bộ có xem trước nhỏ.
import { useEffect, useRef, useState } from "react";
import { THEMES, setTheme, useTheme } from "../../lib/theme";
import { Icon } from "./Icon";

export function ThemePicker() {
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

  return (
    <div ref={wrapRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="menu"
        aria-expanded={open}
        title="Đổi giao diện"
        className={`inline-flex h-9 items-center gap-2 rounded-full border px-3 text-xs font-medium transition-[border-color,background-color,color,transform] duration-300 active:scale-[0.97] ${
          open
            ? "border-fg/30 bg-fg/[0.08] text-fg"
            : "border-fg/10 bg-fg/[0.04] text-fg-dim hover:-translate-y-px hover:border-fg/25 hover:text-fg"
        }`}
      >
        <Icon name="palette" size={15} />
        <span className="hidden xl:inline">Giao diện</span>
        {/* 3 chấm màu của bộ đang dùng */}
        <span className="flex -space-x-1">
          {[active.swatch.a1, active.swatch.a2, active.swatch.a3].map((c) => (
            <span
              key={c}
              className="h-3 w-3 rounded-full ring-2 ring-bg"
              style={{ background: c }}
            />
          ))}
        </span>
      </button>

      {open && (
        <div
          role="menu"
          aria-label="Chọn giao diện"
          className="absolute right-0 top-full z-50 mt-3 w-[min(600px,calc(100vw-2rem))] rounded-[24px] border border-fg/[0.12] bg-surface/95 p-2.5 shadow-pop backdrop-blur-xl animate-scale-in"
        >
          <div className="flex items-center justify-between px-2 pb-2 pt-1">
            <span className="eyebrow">Giao diện</span>
            <span className="text-[11px] text-muted">Lưu tự động</span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {(["dark", "light"] as const).map((mode) => (
              <div
                key={mode}
                className="rounded-[18px] border border-border/70 bg-surface-2/40 p-1"
              >
                <div className="flex items-center gap-1.5 px-2 pb-1.5 pt-1 text-[11px] font-medium text-fg-dim">
                  <span
                    className={`h-2.5 w-2.5 rounded-full ring-1 ring-fg/20 ${mode === "dark" ? "bg-[#111]" : "bg-white"}`}
                  />
                  {mode === "dark" ? "Tối" : "Sáng"}
                </div>
                <div className="space-y-1">
                  {THEMES.filter((t) => t.mode === mode).map((t) => {
                    const isActive = t.id === theme;
                    return (
                      <button
                        key={t.id}
                        type="button"
                        role="menuitemradio"
                        aria-checked={isActive}
                        onClick={() => setTheme(t.id)}
                        className={`group flex w-full items-center gap-3 rounded-[14px] border p-2 text-left transition-all duration-300 ${
                          isActive
                            ? "border-fg/25 bg-fg/[0.06]"
                            : "border-transparent hover:border-border-strong hover:bg-surface-2"
                        }`}
                      >
                        {/* xem trước thu nhỏ: nền + thanh + 3 màu nhấn */}
                        <span
                          className="relative h-11 w-16 shrink-0 overflow-hidden rounded-[10px] ring-1 ring-fg/10"
                          style={{ background: t.swatch.bg }}
                        >
                          <span
                            className="absolute inset-y-0 left-0 w-3.5"
                            style={{ background: t.swatch.surface }}
                          />
                          <span
                            className="absolute left-5 right-1.5 top-1.5 h-2.5 rounded-sm"
                            style={{
                              background: t.swatch.surface,
                              boxShadow: `inset 0 1px 0 ${t.swatch.a1}`,
                            }}
                          />
                          <span className="absolute bottom-1.5 left-5 flex gap-1">
                            {[t.swatch.a1, t.swatch.a2, t.swatch.a3].map(
                              (c) => (
                                <span
                                  key={c}
                                  className="h-2.5 w-2.5 rounded-full"
                                  style={{ background: c }}
                                />
                              ),
                            )}
                          </span>
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block text-[13px] font-medium text-fg">
                            {t.name}
                          </span>
                          <span className="block text-[11px] text-muted">
                            {t.hint}
                          </span>
                        </span>
                        <span
                          className={`grid h-5 w-5 shrink-0 place-items-center rounded-full transition-all ${
                            isActive
                              ? "bg-fg text-bg"
                              : "border border-border-strong text-transparent group-hover:border-muted"
                          }`}
                        >
                          <Icon name="check" size={12} strokeWidth={3} />
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
