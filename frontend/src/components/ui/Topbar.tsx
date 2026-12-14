// Topbar: breadcrumb trang + trạng thái backend (health) + nút "?" mở GuideDrawer.
import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useHealth } from "../../hooks/useQueries";
import { GuideDrawer } from "./GuideDrawer";
import { Icon } from "./Icon";
import { BrandMark } from "./Sidebar";
import { ThemePicker } from "./ThemePicker";
import { ApiError, API_URL } from "../../api/client";
import { useToast } from "./Toast";

const TITLES: Record<string, string> = {
  "/": "Tổng quan",
  "/benchmark": "Benchmark",
  "/workspace": "Duyệt nhãn",
  "/reports": "Báo cáo",
  "/library": "Thư viện",
  "/docs": "Tài liệu",
  "/logs": "Nhật ký hệ thống",
};

export function Topbar() {
  const { openSettings } = useToast();
  const h = useHealth();
  const workerOffline = h.error instanceof ApiError && h.error.code === "sandbox_unavailable";
  const [guideOpen, setGuideOpen] = useState(false);
  const { pathname } = useLocation();
  const title = TITLES[pathname] ?? "";

  return (
    <>
      <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center justify-between gap-1 border-b border-border bg-surface px-2 backdrop-blur-md sm:gap-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5 text-[13px]">
          <span className="sm:hidden">
            <BrandMark size={26} />
          </span>
          <span className="hidden text-muted sm:inline">Dự án M25</span>
          <Icon
            name="chevron-right"
            size={14}
            className="hidden text-border-strong sm:block"
          />
          <span key={title} className="truncate font-medium text-fg animate-fade-in">
            {title}
          </span>
        </div>

        <div className="flex items-center gap-1 sm:gap-2">
          <span className="flex items-center gap-2 text-xs text-muted" role="status" title={workerOffline ? "Kiểm tra script/worker_api.py và SANDBOX_URL" : API_URL}>
            <span className={`h-2 w-2 rounded-full ${h.isPending ? "bg-muted" : h.isError ? "bg-danger" : "bg-ok"}`} />
            {h.isPending ? "Đang kết nối" : workerOffline ? "Sandbox ngoại tuyến" : h.isError ? "Mất kết nối" : "Đã kết nối"}
            {h.isSuccess && <span className="hidden items-center gap-1.5 border-l border-border pl-3 lg:flex">
              <Icon name="chip" size={14} />{h.data.cuda_available ? h.data.gpu_name || "CUDA" : "CPU"}
              <span className="ml-1 font-mono text-[11px]">v{h.data.version}</span>
            </span>}
          </span>
          <span className="mx-2 hidden h-4 w-px bg-border sm:block" />
          <ThemePicker />
          <button type="button" onClick={openSettings} aria-label="Cài đặt thông báo" title="Cài đặt thông báo"
            className="grid h-8 w-8 shrink-0 place-items-center rounded-md text-fg-dim hover:bg-surface-2">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
              <path d="M18 8a6 6 0 0 0-12 0v5l-2 3h16l-2-3V8ZM10 20h4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <button
            type="button"
            onClick={() => setGuideOpen(true)}
            className="inline-flex h-8 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium text-fg-dim transition-colors hover:border-border-strong hover:bg-surface-2 hover:text-fg"
            title="Hướng dẫn"
            aria-label="Mở hướng dẫn"
          >
            <Icon name="help" size={15} />
            <span className="hidden sm:inline">Hướng dẫn</span>
          </button>
        </div>
      </header>
      <GuideDrawer open={guideOpen} onClose={() => setGuideOpen(false)} />
    </>
  );
}
