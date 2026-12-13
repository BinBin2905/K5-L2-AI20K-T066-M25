// Palette cố định — A=blue, B=orange; class theo hash tên.
const CLASS_HUES = [200, 340, 50, 130, 280, 20, 160, 320, 80, 240];

export const SLOT_COLORS = ["#4ea1ff", "#f59e0b"] as const;

export function slotColor(index: number): string {
  return SLOT_COLORS[index % SLOT_COLORS.length];
}

export function classColor(name: string): string {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
  const hue = CLASS_HUES[h % CLASS_HUES.length];
  return `hsl(${hue} 70% 55%)`;
}
