// Chọn giao diện (theme): lưu localStorage, đặt data-theme trên <html>, cho phép subscribe.
import { useSyncExternalStore } from "react";

export type ThemeId =
  | "studio"
  | "daylight"
  | "noir"
  | "frost"
  | "graphite"
  | "midnight"
  | "aubergine"
  | "forest"
  | "ember"
  | "paper"
  | "cream"
  | "porcelain"
  | "mintlight"
  | "sunset";

// Màu xem trước trong bảng chọn (khớp với biến CSS trong index.css).
export const THEMES: {
  id: ThemeId;
  mode: "dark" | "light";
  name: string;
  hint: string;
  swatch: { bg: string; surface: string; a1: string; a2: string; a3: string };
}[] = [
  {
    id: "studio",
    mode: "dark",
    name: "Studio",
    hint: "Xám trung tính · chàm",
    swatch: { bg: "#0b0b0d", surface: "#19191d", a1: "#5c7cfa", a2: "#38bdaa", a3: "#e8ab52" },
  },
  {
    id: "noir",
    mode: "dark",
    name: "Noir",
    hint: "Đen tuyền · đơn sắc",
    swatch: { bg: "#050506", surface: "#151518", a1: "#f4f4f2", a2: "#96b8dc", a3: "#d6ba96" },
  },
  {
    id: "graphite",
    mode: "dark",
    name: "Than chì",
    hint: "Trung tính · chanh",
    swatch: { bg: "#0b0c0e", surface: "#181b1f", a1: "#c8f25a", a2: "#5cc8e0", a3: "#a78bfa" },
  },
  {
    id: "midnight",
    mode: "dark",
    name: "Xanh đêm",
    hint: "Lạnh · ngọc bích",
    swatch: { bg: "#080c16", surface: "#131b2d", a1: "#5eead4", a2: "#818cf8", a3: "#f472b6" },
  },
  {
    id: "aubergine",
    mode: "dark",
    name: "Tím mận",
    hint: "Mềm · oải hương",
    swatch: { bg: "#0f0b13", surface: "#1e1626", a1: "#c4a7ff", a2: "#f48fb1", a3: "#7dd3fc" },
  },
  {
    id: "forest",
    mode: "dark",
    name: "Rừng thông",
    hint: "Dịu mắt · bạc hà",
    swatch: { bg: "#090e0c", surface: "#141d19", a1: "#6ee7b7", a2: "#eac86e", a3: "#7dd3fc" },
  },
  {
    id: "ember",
    mode: "dark",
    name: "Hổ phách",
    hint: "Ấm · cà phê",
    swatch: { bg: "#100c0a", surface: "#1f1915", a1: "#fbbf70", a2: "#7dd3c0", a3: "#f48f78" },
  },
  {
    id: "daylight",
    mode: "light",
    name: "Daylight",
    hint: "Trắng · chàm",
    swatch: { bg: "#f5f6f8", surface: "#ffffff", a1: "#4263eb", a2: "#0d9488", a3: "#c47112" },
  },
  {
    id: "frost",
    mode: "light",
    name: "Frost",
    hint: "Trắng sương · đơn sắc",
    swatch: { bg: "#f3f3f1", surface: "#ffffff", a1: "#121214", a2: "#2e62a0", a3: "#96622c" },
  },
  {
    id: "paper",
    mode: "light",
    name: "Giấy trắng",
    hint: "Sạch · cam",
    swatch: { bg: "#faf8f5", surface: "#ffffff", a1: "#ea580c", a2: "#0d9488", a3: "#4f46e5" },
  },
  {
    id: "cream",
    mode: "light",
    name: "Kem đào",
    hint: "Ấm · cam đào",
    swatch: { bg: "#fcf7f1", surface: "#fffdf9", a1: "#e86540", a2: "#c88014", a3: "#7058c4" },
  },
  {
    id: "porcelain",
    mode: "light",
    name: "Sứ trắng",
    hint: "Mát · cam + chàm",
    swatch: { bg: "#f6f8fb", surface: "#ffffff", a1: "#ea6c0a", a2: "#4f46e5", a3: "#0d9488" },
  },
  {
    id: "mintlight",
    mode: "light",
    name: "Bạc hà sáng",
    hint: "Tươi · cam + lục",
    swatch: { bg: "#f6faf8", surface: "#ffffff", a1: "#e66014", a2: "#059669", a3: "#0284c7" },
  },
  {
    id: "sunset",
    mode: "light",
    name: "Hoàng hôn",
    hint: "Nổi bật · cam đất",
    swatch: { bg: "#faf6f3", surface: "#ffffff", a1: "#d65422", a2: "#db2777", a3: "#7c3aed" },
  },
];

// Chỉ lưu khi người dùng tự chọn; chưa chọn thì dùng mặc định Studio.
const KEY = "ui:theme:v2";
const DEFAULT_THEME: ThemeId = "studio";
const listeners = new Set<() => void>();

function read(): ThemeId {
  try {
    const v = window.localStorage.getItem(KEY) as ThemeId | null;
    if (v && THEMES.some((t) => t.id === v)) return v;
  } catch {
    /* noop */
  }
  return DEFAULT_THEME;
}

let current: ThemeId = typeof window === "undefined" ? DEFAULT_THEME : read();

/** Gọi 1 lần trước khi render để không bị nháy màu. */
export function initTheme() {
  document.documentElement.dataset.theme = current;
}

let switchTimer: ReturnType<typeof setTimeout> | undefined;

export function setTheme(id: ThemeId) {
  if (id === current) return;
  const html = document.documentElement;
  html.classList.add("theme-switching");
  current = id;
  html.dataset.theme = id;
  try {
    window.localStorage.setItem(KEY, id);
  } catch {
    /* noop */
  }
  listeners.forEach((l) => l());
  clearTimeout(switchTimer);
  switchTimer = setTimeout(() => html.classList.remove("theme-switching"), 400);
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

export function useTheme(): ThemeId {
  return useSyncExternalStore(subscribe, () => current, () => current);
}

/** Đọc một token màu hiện tại dưới dạng "rgb(r, g, b)" hoặc kèm alpha. */
export function cssColor(name: string, alpha?: number): string {
  const raw = getComputedStyle(document.documentElement)
    .getPropertyValue(`--${name}`)
    .trim();
  const parts = raw.split(/\s+/).join(", ");
  return alpha === undefined ? `rgb(${parts})` : `rgba(${parts}, ${alpha})`;
}
