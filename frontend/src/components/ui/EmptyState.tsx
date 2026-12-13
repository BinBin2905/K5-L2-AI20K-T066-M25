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
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border-strong px-6 py-8 text-center animate-fade-in">
      <div className="mb-2.5 grid h-9 w-9 place-items-center rounded-lg bg-surface-3 text-muted">
        <Icon name={icon} size={17} />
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
