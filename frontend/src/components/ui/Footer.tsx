// Chân trang mảnh: tên app + endpoint API đang dùng.
import { API_URL } from "../../api/client";
import { BrandMark } from "./BrandMark";

export function Footer() {
  return (
    <footer className="mx-auto w-full max-w-[1400px] px-4 pb-8 pt-16 sm:px-6 lg:px-8">
      <div className="flex flex-col items-center justify-between gap-3 border-t border-border/60 pt-6 text-xs text-muted sm:flex-row">
        <span className="flex items-center gap-2.5">
          <BrandMark size={20} />
          <span>
            <span className="font-medium text-fg-dim">RT-DETR Lab</span>
            <span className="mx-1.5 text-border-strong">/</span>
            Pre-annotation
          </span>
        </span>
        <span className="flex items-center gap-2 font-mono text-[11px]" title={API_URL}>
          <span className="eyebrow !text-[10px]">API</span>
          {API_URL.replace(/^https?:\/\//, "")}
        </span>
      </div>
    </footer>
  );
}
