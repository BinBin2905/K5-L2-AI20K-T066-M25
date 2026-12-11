// Thanh điều hướng nổi kiểu kính: logo · menu (pill trượt theo hover/active) · trạng thái backend
// (health) · chọn giao diện · nút "Hướng dẫn" mở GuideDrawer.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { useHealth } from "../../hooks/useQueries";
import { GuideDrawer } from "./GuideDrawer";
import { Icon, type IconName } from "./Icon";
import { BrandMark } from "./BrandMark";
import { ThemePicker } from "./ThemePicker";
import { API_URL } from "../../api/client";

type NavItem = { to: string; label: string; hint: string; icon: IconName };

// Xếp theo đúng thứ tự quy trình: dữ liệu → chạy → duyệt → báo cáo.
const NAV: NavItem[] = [
  { to: "/library", label: "Library", hint: "Ảnh, GT, model", icon: "library" },
  { to: "/benchmark", label: "Benchmark", hint: "Chạy & so sánh model", icon: "benchmark" },
  { to: "/workspace", label: "Workspace", hint: "Duyệt & sửa nhãn", icon: "workspace" },
  { to: "/reports", label: "Reports", hint: "Series & lịch sử job", icon: "reports" },
];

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

// Menu desktop: một viên nền trượt tới link đang hover, về link đang mở khi rời chuột.
function DesktopNav() {
  const { pathname } = useLocation();
  const navRef = useRef<HTMLElement>(null);
  const pillRef = useRef<HTMLSpanElement>(null);

  const moveTo = useCallback((el: HTMLElement | null | undefined) => {
    const pill = pillRef.current;
    if (!pill) return;
    if (!el) {
      pill.style.opacity = "0";
      return;
    }
    pill.style.opacity = "1";
    pill.style.width = `${el.offsetWidth}px`;
    pill.style.transform = `translateX(${el.offsetLeft}px)`;
  }, []);

  const toActive = useCallback(() => {
    moveTo(navRef.current?.querySelector<HTMLElement>('a[aria-current="page"]'));
  }, [moveTo]);

  useLayoutEffect(() => {
    toActive();
  }, [pathname, toActive]);

  // font tải xong / đổi cỡ cửa sổ → đo lại
  useEffect(() => {
    const nav = navRef.current;
    if (!nav) return;
    const ro = new ResizeObserver(() => toActive());
    ro.observe(nav);
    return () => ro.disconnect();
  }, [toActive]);

  return (
    <nav
      ref={navRef}
      aria-label="Điều hướng chính"
      onMouseLeave={toActive}
      onBlur={toActive}
      className="relative hidden items-center rounded-full p-1 lg:flex"
    >
      <span
        ref={pillRef}
        aria-hidden="true"
        className="absolute bottom-1 left-0 top-1 rounded-full bg-fg/[0.07] opacity-0 shadow-[inset_0_0_0_1px_rgb(var(--fg)/0.1),inset_0_1px_0_rgb(var(--fg)/0.08)] transition-[transform,width,opacity] duration-500 ease-out-expo"
      />
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          title={n.hint}
          onMouseEnter={(e) => moveTo(e.currentTarget)}
          onFocus={(e) => moveTo(e.currentTarget)}
          className={({ isActive }) =>
            `relative z-[1] inline-flex h-9 items-center rounded-full px-4 text-[13px] font-medium transition-colors duration-300 ${
              isActive ? "text-fg" : "text-muted hover:text-fg"
            }`
          }
        >
          {n.label}
        </NavLink>
      ))}
    </nav>
  );
}

function MobileNav() {
  return (
    <nav
      aria-label="Điều hướng chính"
      className="mx-auto mt-2 flex max-w-[1400px] gap-1 overflow-x-auto rounded-full border border-border/70 bg-bg/60 p-1 backdrop-blur-xl lg:hidden"
    >
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          className={({ isActive }) =>
            `inline-flex flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1.5 text-xs font-medium transition-colors duration-300 ${
              isActive
                ? "bg-fg/[0.08] text-fg shadow-[inset_0_0_0_1px_rgb(var(--fg)/0.1)]"
                : "text-muted hover:text-fg"
            }`
          }
        >
          <Icon name={n.icon} size={14} className="hidden min-[420px]:block" />
          {n.label}
        </NavLink>
      ))}
    </nav>
  );
}

function HealthPill() {
  const h = useHealth();
  if (h.isError || !h.data) {
    return (
      <span
        className="inline-flex h-9 items-center gap-2 rounded-full border border-danger/25 bg-danger/[0.08] px-3 text-xs font-medium text-danger"
        title={`Mất kết nối backend · ${API_URL}`}
      >
        <StatusDot tone="danger" />
        <span className="hidden sm:inline">Offline</span>
      </span>
    );
  }
  const d = h.data;
  const info = [d.status, d.cuda_available ? "CUDA" : "CPU", d.gpu_name, `v${d.version}`]
    .filter(Boolean)
    .join(" · ");
  return (
    <span
      className="inline-flex h-9 items-center gap-2 rounded-full border border-fg/10 bg-fg/[0.04] px-3 text-xs font-medium text-fg-dim"
      title={`${info} · ${API_URL}`}
    >
      <StatusDot tone="ok" />
      <span className="hidden sm:inline">{d.status}</span>
      <span className="hidden h-3.5 w-px bg-border-strong lg:block" />
      <span
        className={`hidden items-center gap-1 lg:inline-flex ${d.cuda_available ? "text-fg" : "text-warn"}`}
      >
        <Icon name="chip" size={13} />
        {d.cuda_available ? "CUDA" : "CPU"}
      </span>
      {d.gpu_name && (
        <span className="hidden max-w-[160px] truncate text-muted 2xl:inline">
          {d.gpu_name}
        </span>
      )}
      <span className="hidden font-mono text-[11px] text-muted xl:inline">v{d.version}</span>
    </span>
  );
}

export function Topbar() {
  const [guideOpen, setGuideOpen] = useState(false);
  const [scrolled, setScrolled] = useState(() => window.scrollY > 8);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <>
      <header className="sticky top-0 z-40 px-3 pt-3 sm:px-5">
        <div
          className={`relative z-10 mx-auto flex h-[60px] max-w-[1400px] items-center gap-3 rounded-[22px] border pl-3 pr-2 backdrop-blur-xl transition-[background-color,border-color,box-shadow] duration-500 sm:pl-4 ${
            scrolled
              ? "border-fg/[0.12] bg-bg/70 shadow-[0_18px_40px_-20px_rgb(0_0_0/0.6),inset_0_1px_0_rgb(var(--fg)/0.06)]"
              : "border-fg/[0.08] bg-bg/35 shadow-[inset_0_1px_0_rgb(var(--fg)/0.05)]"
          }`}
        >
          <NavLink
            to="/benchmark"
            className="group flex shrink-0 items-center gap-2.5 rounded-full"
            aria-label="RT-DETR Lab — về Benchmark"
          >
            <span className="transition-transform duration-500 ease-out-expo group-hover:rotate-[-8deg] group-hover:scale-105">
              <BrandMark size={30} />
            </span>
            <span className="hidden leading-tight sm:block">
              <span className="block text-[14.5px] font-semibold tracking-[-0.02em] text-fg">
                RT-DETR Lab
              </span>
              <span className="block text-[10.5px] tracking-[0.02em] text-muted">
                Pre-annotation
              </span>
            </span>
          </NavLink>

          <div className="flex flex-1 justify-center">
            <DesktopNav />
          </div>

          <div className="flex items-center gap-1.5">
            <HealthPill />
            <ThemePicker />
            <button
              type="button"
              onClick={() => setGuideOpen(true)}
              className="btn-sheen group relative inline-flex h-9 items-center gap-1.5 overflow-hidden rounded-full border border-fg/15 bg-fg/[0.04] px-3.5 text-xs font-medium text-fg shadow-[inset_0_1px_0_rgb(var(--fg)/0.08)] transition-[border-color,background-color,transform] duration-300 hover:-translate-y-px hover:border-fg/30 hover:bg-fg/[0.08] active:scale-[0.97]"
              title="Hướng dẫn"
              aria-label="Mở hướng dẫn"
            >
              <Icon
                name="sparkle"
                size={15}
                className="transition-transform duration-500 ease-out-expo group-hover:rotate-[20deg] group-hover:scale-110"
              />
              <span className="hidden sm:inline">Hướng dẫn</span>
            </button>
          </div>
        </div>
        <MobileNav />
      </header>
      <GuideDrawer open={guideOpen} onClose={() => setGuideOpen(false)} />
    </>
  );
}
