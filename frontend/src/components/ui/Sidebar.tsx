// Sidebar trái + nav. Thu gọn dưới 1024px.
import { NavLink } from "react-router-dom";

const NAV = [
  { to: "/benchmark", label: "Benchmark", icon: "▶" },
  { to: "/workspace", label: "Workspace", icon: "✎" },
  { to: "/reports", label: "Reports", icon: "≡" },
  { to: "/library", label: "Library", icon: "▤" },
];

export function Sidebar() {
  return (
    <aside className="bg-surface border-r border-border w-56 shrink-0 hidden lg:flex flex-col">
      <div className="px-4 py-4 border-b border-border">
        <div className="text-xs uppercase text-muted tracking-widest">
          Pre-Annotation
        </div>
        <div className="text-sm font-semibold">RT-DETR Dashboard</div>
      </div>
      <nav className="p-2 space-y-1">
        {NAV.map((n) => (
          <NavLink
            key={n.to}
            to={n.to}
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-2 rounded text-sm border ${
                isActive
                  ? "bg-surface-2 border-border text-accent"
                  : "border-transparent text-fg hover:bg-surface-2"
              }`
            }
          >
            <span className="w-5 text-center opacity-70">{n.icon}</span>
            {n.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}

export function MobileNav() {
  return (
    <div className="lg:hidden flex gap-1 p-2 bg-surface border-b border-border overflow-x-auto">
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          className={({ isActive }) =>
            `px-3 py-1 rounded text-xs whitespace-nowrap border ${
              isActive
                ? "bg-surface-2 border-border text-accent"
                : "border-transparent"
            }`
          }
        >
          {n.label}
        </NavLink>
      ))}
    </div>
  );
}
