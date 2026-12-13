// Tailwind config — token màu là kênh RGB trong CSS variable để dùng được độ trong suốt
// (vd. bg-accent/10, border-danger/40). Hiệu ứng động ngắn, nhẹ, kiểu ứng dụng.
/** @type {import('tailwindcss').Config} */
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

const EASE_OUT = "cubic-bezier(0.22, 1, 0.36, 1)";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: token("bg"),
        surface: token("surface"),
        "surface-2": token("surface-2"),
        "surface-3": token("surface-3"),
        border: token("border"),
        "border-strong": token("border-strong"),
        muted: token("muted"),
        fg: token("fg"),
        "fg-dim": token("fg-dim"),
        accent: token("accent"),
        "accent-fg": token("accent-fg"),
        "accent-2": token("accent-2"),
        "accent-3": token("accent-3"),
        danger: token("danger"),
        warn: token("warn"),
        ok: token("ok"),
      },
      fontFamily: {
        sans: [
          '"Be Vietnam Pro"',
          "ui-sans-serif",
          "system-ui",
          '"Segoe UI"',
          "sans-serif",
        ],
        mono: [
          '"JetBrains Mono Variable"',
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
      fontSize: {
        "2xs": ["10px", { lineHeight: "14px" }],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        pop: "var(--shadow-pop)",
        glow: "0 0 0 3px rgb(var(--accent) / 0.16)",
      },
      transitionTimingFunction: {
        "out-expo": EASE_OUT,
      },
      keyframes: {
        enter: {
          from: { opacity: "0", transform: "translateY(4px)" },
          to: { opacity: "1", transform: "none" },
        },
        "fade-in": { from: { opacity: "0" }, to: { opacity: "1" } },
        "scale-in": {
          from: { opacity: "0", transform: "scale(0.98)" },
          to: { opacity: "1", transform: "none" },
        },
        "pop-in": {
          from: { opacity: "0", transform: "translateY(-4px) scale(0.98)" },
          to: { opacity: "1", transform: "none" },
        },
        "slide-in-right": {
          from: { transform: "translateX(16px)", opacity: "0" },
          to: { transform: "none", opacity: "1" },
        },
        "slide-in-left": {
          from: { transform: "translateX(-100%)" },
          to: { transform: "none" },
        },
        "toast-in": {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "none" },
        },
        shimmer: {
          from: { backgroundPosition: "200% 0" },
          to: { backgroundPosition: "-200% 0" },
        },
        stripes: {
          from: { backgroundPosition: "0 0" },
          to: { backgroundPosition: "16px 0" },
        },
        ping: {
          "75%, 100%": { transform: "scale(2.2)", opacity: "0" },
        },
        "toast-timer": { from: { transform: "scaleX(1)" }, to: { transform: "scaleX(0)" } },
      },
      // Hiệu ứng xuất hiện dùng fill "backwards": chạy xong là trả về style thường. Nếu giữ
      // transform sau khi chạy ("both"), Chrome coi khối đó là mốc định vị cho phần tử
      // position:fixed bên trong → modal/drawer bị lệch.
      animation: {
        enter: `enter 260ms ${EASE_OUT} backwards`,
        "fade-up": `enter 260ms ${EASE_OUT} backwards`,
        "fade-in": "fade-in 160ms ease-out backwards",
        "scale-in": `scale-in 180ms ${EASE_OUT} backwards`,
        "pop-in": `pop-in 160ms ${EASE_OUT} backwards`,
        "slide-in-right": `slide-in-right 240ms ${EASE_OUT} backwards`,
        "slide-in-left": `slide-in-left 240ms ${EASE_OUT} backwards`,
        "toast-in": `toast-in 220ms ${EASE_OUT} backwards`,
        shimmer: "shimmer 1.6s linear infinite",
        stripes: "stripes 0.6s linear infinite",
        "ping-slow": "ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite",
        "toast-timer": "toast-timer 5s linear both",
      },
    },
  },
  plugins: [],
};
