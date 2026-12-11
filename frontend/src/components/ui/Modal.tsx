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
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm animate-fade-in"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        className={`w-full rounded-[24px] border border-fg/[0.12] bg-surface/95 shadow-pop backdrop-blur-xl animate-scale-in ${width}`}
      >
        <header className="flex items-center justify-between border-b border-border/70 px-6 py-4">
          <h3 className="text-[15px] font-medium tracking-[-0.01em]">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng"
            className="grid h-8 w-8 place-items-center rounded-full text-muted transition-[background-color,color,transform] duration-300 hover:rotate-90 hover:bg-fg/[0.08] hover:text-fg"
          >
            <Icon name="x" size={15} />
          </button>
        </header>
        <div className="p-6">{children}</div>
      </div>
    </div>,
    document.body,
  );
}
