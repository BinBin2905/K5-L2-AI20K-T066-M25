// Topbar: breadcrumb trang + trạng thái backend (health) + nút "?" mở GuideDrawer.
import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useHealth } from "../../hooks/useQueries";
import { Badge } from "./Badge";
import { GuideDrawer } from "./GuideDrawer";
import { Icon } from "./Icon";
import { BrandMark } from "./Sidebar";
import { ThemePicker } from "./ThemePicker";
import { API_URL } from "../../api/client";
import { useToast } from "./Toast";

const TITLES: Record<string, string> = {
  "/benchmark": "Benchmark",
  "/workspace": "Workspace",
  "/reports": "Reports",
  "/library": "Library",
  "/logs": "Nhật ký hệ thống",
};

function StatusDot({ tone }: { tone: "ok" | "danger" }) {
  const c = tone === "ok" ? "bg-ok" : "bg-danger";
  return (
    <span className="relative flex h-2 w-2">
      <span
        className={`absolute inline-flex h-full w-full rounded-full opacity-60 animate-ping-slow ${c}`}
      />
      <span className={`relative inline-flex h-2 w-2 rounded-full ${c}`} />
    </span>
  );
}

export function Topbar() {
  const { openSettings } = useToast();
  const h = useHealth();
  const isError = h.isError;
  const [guideOpen, setGuideOpen] = useState(false);
  const { pathname } = useLocation();
  const title = TITLES[pathname] ?? "";

  return (
    <>
      <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center justify-between gap-1 border-b border-border bg-bg/80 px-2 backdrop-blur-md sm:gap-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5 text-[13px]">
          <span className="lg:hidden">
            <BrandMark size={26} />
          </span>
          <span className="hidden text-muted sm:inline">RT-DETR Lab</span>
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
          {isError || !h.data ? (
            <span
              className="inline-flex h-7 items-center gap-2 rounded-full border border-danger/25 bg-danger/[0.08] pl-2.5 pr-3 text-xs font-medium text-danger"
              title={`Mất kết nối backend · ${API_URL}`}
            >
              <StatusDot tone="danger" />
              Backend offline
            </span>
          ) : (
            <>
              <span
                className="inline-flex h-7 items-center gap-2 rounded-full border border-ok/25 bg-ok/[0.08] pl-2.5 pr-3 text-xs font-medium text-ok"
                title={API_URL}
              >
                <StatusDot tone="ok" />
                {h.data.status}
              </span>
              <span className="hidden items-center gap-1.5 md:inline-flex">
                <Badge tone={h.data.cuda_available ? "accent" : "warn"}>
                  <Icon name="chip" size={12} />
                  {h.data.cuda_available ? "CUDA" : "CPU"}
                </Badge>
                {h.data.gpu_name && (
                  <Badge tone="muted">{h.data.gpu_name}</Badge>
                )}
                <Badge tone="muted">v{h.data.version}</Badge>
              </span>
            </>
          )}
          <span className="mx-1 hidden h-5 w-px bg-border sm:block" />
          <ThemePicker />
          <button type="button" onClick={openSettings} aria-label="Cài đặt thông báo" title="Cài đặt thông báo"
            className="grid h-8 w-8 shrink-0 place-items-center rounded-md border border-border bg-surface text-fg-dim hover:bg-surface-2">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
              <path d="M18 8a6 6 0 0 0-12 0v5l-2 3h16l-2-3V8ZM10 20h4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
          <button
            type="button"
            onClick={() => setGuideOpen(true)}
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 text-xs font-medium text-fg-dim transition-colors hover:border-border-strong hover:bg-surface-2 hover:text-fg"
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
