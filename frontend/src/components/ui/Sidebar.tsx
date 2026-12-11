import { positions, type NavPosition } from "../../lib/navPosition";
// Sidebar trái + nav. Thu gọn dưới 1024px.
import { NavLink } from "react-router-dom";
import { Icon, type IconName } from "./Icon";
import { labels } from "../../content/labels";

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
      { to: "/logs", label: "Nhật ký", hint: "Tra cứu log API", icon: "terminal" },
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

export function Sidebar({ position, collapsed, setPosition, toggle }: {
  position: NavPosition;
  collapsed: boolean;
  setPosition: (position: NavPosition) => void;
  toggle: () => void;
}) {
  const horizontal = position === "top" || position === "bottom";
  return <aside className={`flex min-w-0 shrink-0 gap-2 border border-border bg-surface p-2 ${horizontal ? "flex-wrap items-center" : `flex-col ${collapsed ? "w-16" : "w-36 md:w-56"}`}`}>
    <div className="flex flex-wrap items-center gap-1">
      <button type="button" className="rounded p-2 hover:bg-surface-3" aria-expanded={!collapsed}
        aria-controls="main-navigation" aria-label={collapsed ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"}
        title={collapsed ? "Mở rộng" : "Thu gọn"} onClick={toggle}><Icon name="layers" size={16} /></button>
      <select className="field min-w-0 max-w-full" aria-label={labels.navigation} title={labels.navigation}
        value={position} onChange={(e) => {
          const chosen = positions.find((item) => item === e.target.value);
          if (chosen) setPosition(chosen);
        }}>
        {positions.map((item, index) => <option key={item} value={item}>{["Trái", "Phải", "Trên", "Dưới"][index]}</option>)}
      </select>
    </div>
    <nav id="main-navigation" aria-label="Điều hướng chính" className={`flex min-w-0 gap-1 ${horizontal ? "flex-wrap" : "flex-col"}`}>
      {NAV.map((item) => <NavLink key={item.to} to={item.to} title={item.label} aria-label={item.label}
        className={({ isActive }) => `flex items-center gap-2 rounded p-2 text-sm ${isActive ? "bg-surface-3 text-fg" : "text-fg-dim hover:bg-surface-2"}`}>
        <Icon name={item.icon} size={16} />{!collapsed && <span className="min-w-0 break-words">{item.label}</span>}
      </NavLink>)}
    </nav>
  </aside>;
}
