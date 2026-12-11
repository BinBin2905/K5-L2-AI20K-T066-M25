// EmptyState — hiển thị khi danh sách rỗng.
import { Icon, type IconName } from "./Icon";

export function EmptyState({
  title,
  hint,
  icon = "layers",
}: {
  title: string;
  hint?: string;
  icon?: IconName;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border-strong/80 bg-surface-2/30 px-6 py-10 text-center animate-fade-in">
      <div className="relative mb-3 grid h-11 w-11 place-items-center rounded-full border border-fg/10 bg-fg/[0.04] text-muted">
        <Icon name={icon} size={18} />
        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full border border-surface bg-border-strong" />
      </div>
      <div className="text-[13px] font-medium text-fg-dim">{title}</div>
      {hint && (
        <div className="mt-1 max-w-sm text-xs leading-relaxed text-muted text-balance">
          {hint}
        </div>
      )}
    </div>
  );
}
