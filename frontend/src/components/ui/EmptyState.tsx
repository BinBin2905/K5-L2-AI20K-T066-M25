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
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border-strong/80 bg-surface-2/30 px-6 py-9 text-center animate-fade-in">
      <div className="relative mb-3 grid h-10 w-10 place-items-center rounded-lg border border-border-strong bg-surface-2 text-muted">
        <Icon name={icon} size={18} />
        <span className="absolute -right-1 -top-1 h-2 w-2 rounded-full border border-surface bg-border-strong" />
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
