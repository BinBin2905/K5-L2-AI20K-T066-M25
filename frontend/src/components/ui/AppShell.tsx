// Khung ứng dụng: sidebar trái (điều hướng theo quy trình, trạng thái backend, giao diện,
// hướng dẫn, thu gọn). Màn hẹp (< 1024px): thanh trên + sidebar mở dạng ngăn kéo.
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { NavLink, useLocation } from "react-router-dom";
import { useHealth } from "../../hooks/useQueries";
import { API_URL } from "../../api/client";
import { GuideDrawer } from "./GuideDrawer";
import { Icon, type IconName } from "./Icon";
import { BrandMark } from "./BrandMark";
import { ThemePicker } from "./ThemePicker";

type NavItem = { to: string; label: string; hint: string; icon: IconName; step: string };

// Xếp theo đúng thứ tự quy trình: dữ liệu → chạy → duyệt → báo cáo.
const NAV: NavItem[] = [
  { to: "/library", label: "Library", hint: "Ảnh, GT, model", icon: "library", step: "01" },
  { to: "/benchmark", label: "Benchmark", hint: "Chạy & so sánh model", icon: "benchmark", step: "02" },
  { to: "/workspace", label: "Workspace", hint: "Duyệt & sửa nhãn", icon: "workspace", step: "03" },
  { to: "/reports", label: "Reports", hint: "Series & lịch sử job", icon: "reports", step: "04" },
];

const COLLAPSE_KEY = "ui:sidebar:collapsed";

function readCollapsed(): boolean {
  try {
    return window.localStorage.getItem(COLLAPSE_KEY) === "1";
  } catch {
    return false;
  }
}

// Danh sách điều hướng: nền mục đang mở trượt mượt sang mục mới khi đổi trang.
function NavList({
  collapsed,
  onNavigate,
}: {
  collapsed: boolean;
  onNavigate?: () => void;
}) {
  const { pathname } = useLocation();
  const listRef = useRef<HTMLDivElement>(null);
  const indRef = useRef<HTMLSpanElement>(null);
  const placedRef = useRef(false);

  const place = useCallback(() => {
    const ind = indRef.current;
    if (!ind) return;
    const el = listRef.current?.querySelector<HTMLElement>('a[aria-current="page"]');
    if (!el) {
      ind.style.opacity = "0";
      return;
    }
    ind.style.opacity = "1";
    ind.style.height = `${el.offsetHeight}px`;
    ind.style.transform = `translateY(${el.offsetTop}px)`;
  }, []);

  useLayoutEffect(() => {
    const ind = indRef.current;
    // Lần đầu đặt thẳng vào vị trí, không trượt từ đầu danh sách.
    if (ind && !placedRef.current) {
      ind.style.transition = "none";
      place();
      void ind.offsetHeight;
      ind.style.transition = "";
      placedRef.current = true;
    } else place();
  }, [pathname, collapsed, place]);

  return (
    <div ref={listRef} className="relative space-y-0.5">
      <span
        ref={indRef}
        aria-hidden="true"
        className="absolute inset-x-0 top-0 rounded-lg bg-fg/[0.07] opacity-0 transition-[transform,opacity] duration-200 ease-out-expo"
      />
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          title={collapsed ? `${n.label} · ${n.hint}` : n.hint}
          onClick={onNavigate}
          className={({ isActive }) =>
            `group relative z-[1] flex h-9 items-center gap-2.5 rounded-lg text-[13px] font-medium transition-colors duration-150 ${
              collapsed ? "justify-center" : "px-2.5"
            } ${isActive ? "text-fg" : "text-fg-dim hover:bg-fg/[0.04] hover:text-fg"}`
          }
        >
          {({ isActive }) => (
            <>
              <Icon
                name={n.icon}
                size={16}
                className={`transition-colors duration-150 ${
                  isActive ? "text-accent" : "text-muted group-hover:text-fg-dim"
                }`}
              />
              {!collapsed && (
                <>
                  <span className="flex-1 truncate">{n.label}</span>
                  <span className="font-mono text-[10.5px] font-normal text-muted/80">
                    {n.step}
                  </span>
                </>
              )}
            </>
          )}
        </NavLink>
      ))}
    </div>
  );
}

function StatusDot({ state }: { state: "ok" | "down" | "loading" }) {
  const c =
    state === "ok"
      ? "bg-ok ring-ok/20"
      : state === "down"
        ? "bg-danger ring-danger/20"
        : "bg-muted ring-muted/20 animate-pulse";
  return <span className={`h-2 w-2 shrink-0 rounded-full ring-[3px] ${c}`} />;
}

function BackendStatus({ collapsed }: { collapsed: boolean }) {
  const h = useHealth();
  const d = !h.isError ? h.data : undefined;
  const state = d ? "ok" : h.isLoading ? "loading" : "down";
  const host = API_URL.replace(/^https?:\/\//, "");
  const info = d
    ? [d.status, d.cuda_available ? "CUDA" : "CPU", d.gpu_name, `v${d.version}`]
        .filter(Boolean)
        .join(" · ")
    : state === "loading"
      ? "Đang kết nối"
      : "Mất kết nối";

  if (collapsed) {
    return (
      <div className="grid h-8 place-items-center" title={`Backend: ${info} · ${API_URL}`}>
        <StatusDot state={state} />
      </div>
    );
  }

  return (
    <div
      className="rounded-lg border border-border bg-surface/70 px-2.5 py-2"
      title={`${info} · ${API_URL}`}
    >
      <div className="flex items-center gap-2 text-xs">
        <StatusDot state={state} />
        <span className="font-medium text-fg">Backend</span>
        <span
          className={
            state === "ok" ? "text-ok" : state === "down" ? "text-danger" : "text-muted"
          }
        >
          {d ? d.status : state === "loading" ? "đang kết nối…" : "offline"}
        </span>
        {d && (
          <span className="ml-auto font-mono text-[10.5px] text-muted">v{d.version}</span>
        )}
      </div>
      {d && (
        <div className="mt-1 flex min-w-0 items-center gap-1.5 text-[11.5px] text-muted">
          <Icon name="chip" size={12} />
          <span className={d.cuda_available ? "text-fg-dim" : "text-warn"}>
            {d.cuda_available ? "CUDA" : "CPU"}
          </span>
          {d.gpu_name && <span className="truncate">· {d.gpu_name}</span>}
        </div>
      )}
      <div className="mt-1 truncate font-mono text-[10.5px] text-muted">{host}</div>
    </div>
  );
}

function SidebarBody({
  collapsed,
  placement,
  onToggle,
  onOpenGuide,
  onNavigate,
}: {
  collapsed: boolean;
  placement: "right" | "up";
  onToggle?: () => void;
  onOpenGuide: () => void;
  onNavigate?: () => void;
}) {
  const row = `flex h-8 w-full items-center gap-2.5 rounded-lg text-[13px] text-fg-dim transition-colors duration-150 hover:bg-fg/[0.05] hover:text-fg ${
    collapsed ? "justify-center" : "px-2.5"
  }`;
  return (
    <div className="flex h-full flex-col">
      <div
        className={`flex h-14 shrink-0 items-center gap-2.5 ${collapsed ? "justify-center" : "px-4"}`}
      >
        <NavLink
          to="/benchmark"
          onClick={onNavigate}
          className="flex min-w-0 items-center gap-2.5 rounded-lg"
          aria-label="RT-DETR Lab — về Benchmark"
        >
          <BrandMark size={26} />
          {!collapsed && (
            <span className="min-w-0 leading-tight">
              <span className="block truncate text-[13.5px] font-semibold tracking-[-0.01em] text-fg">
                RT-DETR Lab
              </span>
              <span className="block truncate text-[11px] text-muted">Pre-annotation</span>
            </span>
          )}
        </NavLink>
      </div>

      <nav aria-label="Điều hướng chính" className="px-3 pt-3">
        {!collapsed && <div className="eyebrow px-2.5 pb-2">Quy trình</div>}
        <NavList collapsed={collapsed} onNavigate={onNavigate} />
      </nav>

      <div className="flex-1" />

      <div className="space-y-2 px-3 pb-3">
        <BackendStatus collapsed={collapsed} />
        <div className="space-y-0.5 border-t border-border pt-2">
          <ThemePicker collapsed={collapsed} placement={placement} />
          <button
            type="button"
            onClick={onOpenGuide}
            className={row}
            title="Hướng dẫn"
            aria-label="Mở hướng dẫn"
          >
            <Icon name="help" size={16} className="text-muted" />
            {!collapsed && <span className="flex-1 text-left">Hướng dẫn</span>}
          </button>
          {onToggle && (
            <button
              type="button"
              onClick={onToggle}
              className={row}
              title={collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
              aria-label={collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
            >
              <Icon
                name="panel-left"
                size={16}
                className={`text-muted transition-transform duration-200 ${collapsed ? "rotate-180" : ""}`}
              />
              {!collapsed && <span className="flex-1 text-left">Thu gọn</span>}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function MobileBar({ onMenu }: { onMenu: () => void }) {
  const { pathname } = useLocation();
  const current = NAV.find((n) => pathname.startsWith(n.to));
  return (
    <header className="sticky top-0 z-40 flex h-12 items-center gap-2 border-b border-border bg-bg/90 px-2 backdrop-blur lg:hidden">
      <button type="button" onClick={onMenu} className="icon-btn" aria-label="Mở menu">
        <Icon name="menu" size={18} />
      </button>
      <BrandMark size={22} />
      <span className="text-[13px] font-semibold text-fg">RT-DETR Lab</span>
      {current && (
        <>
          <span className="text-border-strong">/</span>
          <span className="truncate text-[13px] text-fg-dim">{current.label}</span>
        </>
      )}
    </header>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [guideOpen, setGuideOpen] = useState(false);

  function toggle() {
    setCollapsed((c) => {
      const next = !c;
      try {
        window.localStorage.setItem(COLLAPSE_KEY, next ? "1" : "0");
      } catch {
        /* noop */
      }
      return next;
    });
  }

  useEffect(() => {
    if (!drawerOpen) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setDrawerOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawerOpen]);

  return (
    <div className="flex min-h-screen">
      <aside
        className="sticky top-0 z-30 hidden h-screen shrink-0 border-r border-border bg-bg transition-[width] duration-200 ease-out-expo lg:block"
        style={{ width: collapsed ? 60 : 240 }}
      >
        <SidebarBody
          collapsed={collapsed}
          placement="right"
          onToggle={toggle}
          onOpenGuide={() => setGuideOpen(true)}
        />
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <MobileBar onMenu={() => setDrawerOpen(true)} />
        <main className="flex-1">{children}</main>
      </div>

      {drawerOpen &&
        createPortal(
          <div className="fixed inset-0 z-50 lg:hidden">
            <div
              className="absolute inset-0 bg-black/50 animate-fade-in"
              onClick={() => setDrawerOpen(false)}
            />
            <aside
              role="dialog"
              aria-modal="true"
              aria-label="Menu"
              className="absolute inset-y-0 left-0 w-[264px] max-w-[85vw] border-r border-border bg-bg shadow-pop animate-slide-in-left"
            >
              <SidebarBody
                collapsed={false}
                placement="up"
                onNavigate={() => setDrawerOpen(false)}
                onOpenGuide={() => {
                  setDrawerOpen(false);
                  setGuideOpen(true);
                }}
              />
            </aside>
          </div>,
          document.body,
        )}

      <GuideDrawer open={guideOpen} onClose={() => setGuideOpen(false)} />
    </div>
  );
}
