// Sidebar trái + nav. Thu gọn dưới 1024px.
import { NavLink } from "react-router-dom";
import { Icon, type IconName } from "./Icon";
import { API_URL } from "../../api/client";

type NavItem = { to: string; label: string; hint: string; icon: IconName };

// Thứ tự route giữ nguyên; chỉ chia nhóm để dễ đọc.
const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Đánh giá",
    items: [
      { to: "/benchmark", label: "Benchmark", hint: "Chạy & so sánh model", icon: "benchmark" },
      { to: "/workspace", label: "Workspace", hint: "Duyệt & sửa nhãn", icon: "workspace" },
      { to: "/reports", label: "Reports", hint: "Series & lịch sử job", icon: "reports" },
    ],
  },
  {
    title: "Dữ liệu",
    items: [
      { to: "/library", label: "Library", hint: "Ảnh, GT, model", icon: "library" },
    ],
  },
];

const NAV = NAV_GROUPS.flatMap((g) => g.items);

// Logo: khung bounding-box với góc đánh dấu — gợi ý pre-annotation.
export function BrandMark({ size = 30 }: { size?: number }) {
  return (
    <span
      className="relative grid shrink-0 place-items-center rounded-lg bg-accent text-accent-fg shadow-[inset_0_1px_0_rgb(255_255_255/0.4),0_0_0_1px_rgb(0_0_0/0.4)]"
      style={{ width: size, height: size }}
    >
      <svg
        width={size * 0.62}
        height={size * 0.62}
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={2.4}
        strokeLinecap="round"
        aria-hidden="true"
      >
        <path d="M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5" />
        <rect x="8" y="8" width="8" height="8" rx="1" strokeWidth={2} />
      </svg>
    </span>
  );
}

export function Sidebar() {
  return (
    <aside className="hidden w-[248px] shrink-0 flex-col border-r border-border bg-surface lg:flex">
      <div className="flex h-14 items-center gap-2.5 border-b border-border px-4">
        <BrandMark />
        <div className="min-w-0 leading-tight">
          <div className="text-[13.5px] font-semibold tracking-[-0.01em]">
            RT-DETR Lab
          </div>
          <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted">
            Pre-annotation
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="Điều hướng chính">
        {NAV_GROUPS.map((g) => (
          <div key={g.title}>
            <div className="eyebrow mb-1.5 px-2.5">{g.title}</div>
            <div className="space-y-0.5">
              {g.items.map((n) => (
                <NavLink
                  key={n.to}
                  to={n.to}
                  className={({ isActive }) =>
                    `group relative flex items-center gap-3 rounded-lg px-2.5 py-2 transition-colors duration-150 ${
                      isActive
                        ? "bg-surface-3 text-fg shadow-[inset_0_0_0_1px_rgb(var(--border-strong))]"
                        : "text-fg-dim hover:bg-surface-2 hover:text-fg"
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <span
                        className={`absolute -left-3 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-accent transition-all duration-300 ease-out-expo ${
                          isActive ? "opacity-100" : "scale-y-0 opacity-0"
                        }`}
                      />
                      <span
                        className={`grid h-8 w-8 shrink-0 place-items-center rounded-md border transition-colors ${
                          isActive
                            ? "border-accent/30 bg-accent/10 text-accent"
                            : "border-border bg-surface-2 text-muted group-hover:text-fg-dim"
                        }`}
                      >
                        <Icon name={n.icon} size={16} />
                      </span>
                      <span className="min-w-0 leading-tight">
                        <span className="block text-[13px] font-medium">
                          {n.label}
                        </span>
                        <span className="block truncate text-[11px] text-muted">
                          {n.hint}
                        </span>
                      </span>
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-border px-4 py-3">
        <div className="eyebrow mb-1">Endpoint</div>
        <div className="truncate font-mono text-[11px] text-fg-dim" title={API_URL}>
          {API_URL.replace(/^https?:\/\//, "")}
        </div>
      </div>
    </aside>
  );
}

export function MobileNav() {
  return (
    <div className="flex gap-1 overflow-x-auto border-b border-border bg-surface px-3 py-2 lg:hidden">
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          className={({ isActive }) =>
            `inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border px-2.5 py-1.5 text-xs font-medium transition-colors ${
              isActive
                ? "border-accent/30 bg-accent/10 text-accent"
                : "border-transparent text-fg-dim hover:bg-surface-2"
            }`
          }
        >
          <Icon name={n.icon} size={14} />
          {n.label}
        </NavLink>
      ))}
    </div>
  );
}
