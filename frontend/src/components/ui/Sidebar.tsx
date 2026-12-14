import { positions, type NavPosition } from "../../lib/navPosition";
import { NavLink } from "react-router-dom";
import { Icon, type IconName } from "./Icon";
import { labels } from "../../content/labels";

const nav: { to: string; label: string; icon: IconName }[] = [
  { to: "/", label: "Tổng quan", icon: "overview" },
  { to: "/library", label: "Thư viện", icon: "library" },
  { to: "/benchmark", label: "Benchmark", icon: "benchmark" },
  { to: "/workspace", label: "Duyệt nhãn", icon: "workspace" },
  { to: "/reports", label: "Báo cáo", icon: "reports" },
  { to: "/docs", label: "Tài liệu", icon: "file" },
  { to: "/logs", label: "Nhật ký", icon: "terminal" },
];

// Logo: khung bounding-box với góc đánh dấu — gợi ý pre-annotation.
export function BrandMark({ size = 30 }: { size?: number }) {
  return (
    <span
      className="relative grid shrink-0 place-items-center rounded-lg bg-[#7365ff] text-white"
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
  return <aside className="rail" data-compact={collapsed}>
    <div className="rail-brand">
      <BrandMark size={28} />
      <strong className="text-sm leading-tight">M25 Prelabel Bench</strong>
      <button type="button" className="rounded p-1.5 text-slate-400 hover:text-white" aria-expanded={!collapsed}
        aria-controls="main-navigation" aria-label={collapsed ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"}
        title={collapsed ? "Mở rộng" : "Thu gọn"} onClick={toggle}>
        <svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
          <rect x="2" y="3" width="16" height="14" rx="3"/><path d="M8 3v14"/>
        </svg>
      </button>
    </div>
    <nav id="main-navigation" aria-label="Điều hướng chính">
      <small>Không gian làm việc</small>
      {nav.map(item => <NavLink key={item.to} to={item.to} title={item.label} aria-label={item.label}>
        <Icon name={item.icon} size={17} /><span>{item.label}</span>
      </NavLink>)}
    </nav>
    <label className="rail-position" title={labels.navigation}>
      <Icon name="layers" size={16} /><span>Vị trí</span>
      <select aria-label={labels.navigation} value={position} onChange={e => {
        const chosen = positions.find(item => item === e.target.value);
        if (chosen) setPosition(chosen);
      }}>
        {positions.map((item, index) => <option key={item} value={item}>{["Trái", "Phải", "Trên", "Dưới"][index]}</option>)}
      </select>
    </label>
  </aside>;
}
