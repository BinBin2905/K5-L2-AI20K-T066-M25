// EmptyState — hiển thị khi danh sách rỗng.
export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="text-center text-muted text-sm py-8 border border-dashed border-border rounded">
      <div>{title}</div>
      {hint && <div className="mt-1 text-xs">{hint}</div>}
    </div>
  );
}
