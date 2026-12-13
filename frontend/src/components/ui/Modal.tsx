// Modal tối giản. Esc hoặc bấm nền để đóng. Render qua portal ra <body> để luôn nằm giữa màn
// hình và trên mọi lớp (không bị ảnh hưởng bởi transform/stacking của khối cha).
import React, { useEffect } from "react";
import { createPortal } from "react-dom";
import { Icon } from "./Icon";

export function Modal({
  open,
  onClose,
  title,
  children,
  width = "max-w-lg",
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  children: React.ReactNode;
  width?: string;
}) {
  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 animate-fade-in"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        className={`metal-border w-full rounded-xl bg-surface shadow-pop animate-scale-in ${width}`}
      >
        <span aria-hidden="true" className="metal-sheen" />
        <header className="flex h-12 items-center justify-between border-b border-border pl-5 pr-2.5">
          <h3 className="text-[14px] font-semibold tracking-[-0.01em]">{title}</h3>
          <button type="button" onClick={onClose} aria-label="Đóng" className="icon-btn">
            <Icon name="x" size={15} />
          </button>
        </header>
        <div className="p-5">{children}</div>
      </div>
    </div>,
    document.body,
  );
}
