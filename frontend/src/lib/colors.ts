// Palette cố định — A=xanh dương, B=cam (tông dịu cho nền tối đơn sắc); class theo hash tên.
const CLASS_HUES = [200, 340, 50, 130, 280, 20, 160, 320, 80, 240];

export const SLOT_COLORS = ["#6ea8ff", "#f3a953"] as const;

export function slotColor(index: number): string {
  return SLOT_COLORS[index % SLOT_COLORS.length];
}

export function classColor(name: string): string {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
  const hue = CLASS_HUES[h % CLASS_HUES.length];
  return `hsl(${hue} 70% 55%)`;
}

export function statusColor(status: string): string {
  switch (status) {
    case "done":
    case "ok":
    case "accepted":
      return "#22c55e";
    case "running":
    case "queued":
      return "#4ea1ff";
    case "failed":
    case "rejected":
      return "#ef4444";
    case "missing_gt":
    case "cancelled":
      return "#f59e0b";
    case "pending":
    default:
      return "#7a8bab";
  }
}
