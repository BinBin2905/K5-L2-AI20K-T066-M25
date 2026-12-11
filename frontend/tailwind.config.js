// Tailwind config — theme "Noir" (đen đơn sắc, khói động). Token màu là kênh RGB trong
// CSS variable để dùng được độ trong suốt (vd. bg-accent/10, border-danger/40).
/** @type {import('tailwindcss').Config} */
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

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
        glow: "0 0 0 4px rgb(var(--accent) / 0.08)",
      },
      transitionTimingFunction: {
        "out-expo": "cubic-bezier(0.16, 1, 0.3, 1)",
      },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translateY(10px)" },
          to: { opacity: "1", transform: "none" },
        },
        "fade-in": { from: { opacity: "0" }, to: { opacity: "1" } },
        "scale-in": {
          from: { opacity: "0", transform: "translateY(8px) scale(0.98)" },
          to: { opacity: "1", transform: "none" },
        },
        "slide-in-right": {
          from: { transform: "translateX(24px)", opacity: "0" },
          to: { transform: "none", opacity: "1" },
        },
        "toast-in": {
          from: { opacity: "0", transform: "translateY(10px) scale(0.97)" },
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
          "75%, 100%": { transform: "scale(2.4)", opacity: "0" },
        },
        "toast-timer": { from: { transform: "scaleX(1)" }, to: { transform: "scaleX(0)" } },
        // chữ hiện dần từ mờ nhoè → rõ (tiêu đề hero)
        "blur-in": {
          from: { opacity: "0", filter: "blur(12px)", transform: "translateY(14px)" },
          to: { opacity: "1", filter: "blur(0)", transform: "none" },
        },
        // các khối khói trôi chậm
        "drift-a": {
          "0%": { transform: "translate3d(0,0,0) scale(1)" },
          "50%": { transform: "translate3d(6%,4%,0) scale(1.08)" },
          "100%": { transform: "translate3d(-3%,8%,0) scale(0.96)" },
        },
        "drift-b": {
          "0%": { transform: "translate3d(0,0,0) scale(1)" },
          "50%": { transform: "translate3d(-7%,-3%,0) scale(1.1)" },
          "100%": { transform: "translate3d(-2%,5%,0) scale(1)" },
        },
        "drift-c": {
          "0%": { transform: "translate3d(0,0,0) rotate(0deg)" },
          "100%": { transform: "translate3d(4%,-6%,0) rotate(8deg)" },
        },
        // dải lụa sáng đung đưa nhẹ
        sway: {
          "0%": { transform: "translate3d(0,0,0) rotate(0deg) scale(1)" },
          "100%": { transform: "translate3d(-2.5%,2%,0) rotate(-2.5deg) scale(1.04)" },
        },
        // đốm sáng chạy dọc đường cong (pathLength = 1000)
        comet: { from: { strokeDashoffset: "1000" }, to: { strokeDashoffset: "0" } },
        // chấm trong biểu tượng chuột cuộn
        "scroll-dot": {
          "0%": { transform: "translateY(0)", opacity: "0" },
          "30%": { opacity: "1" },
          "100%": { transform: "translateY(7px)", opacity: "0" },
        },
      },
      // Hiệu ứng xuất hiện dùng fill "backwards": chạy xong là trả về style thường. Nếu giữ
      // transform sau khi chạy ("both"), Chrome coi khối đó là mốc định vị cho phần tử
      // position:fixed bên trong (vd. Modal) → modal bị lệch khỏi màn hình.
      animation: {
        "fade-up": "fade-up 600ms cubic-bezier(0.16, 1, 0.3, 1) backwards",
        "fade-in": "fade-in 200ms ease-out backwards",
        "scale-in": "scale-in 260ms cubic-bezier(0.16, 1, 0.3, 1) backwards",
        "slide-in-right": "slide-in-right 320ms cubic-bezier(0.16, 1, 0.3, 1) backwards",
        "toast-in": "toast-in 280ms cubic-bezier(0.16, 1, 0.3, 1) backwards",
        shimmer: "shimmer 1.6s linear infinite",
        stripes: "stripes 0.6s linear infinite",
        "ping-slow": "ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite",
        "toast-timer": "toast-timer 5s linear both",
        "blur-in": "blur-in 900ms cubic-bezier(0.16, 1, 0.3, 1) backwards",
        "drift-a": "drift-a 28s ease-in-out infinite alternate",
        "drift-b": "drift-b 34s ease-in-out infinite alternate",
        "drift-c": "drift-c 40s ease-in-out infinite alternate",
        sway: "sway 18s ease-in-out infinite alternate",
        comet: "comet 9s cubic-bezier(0.45, 0, 0.55, 1) infinite",
        "scroll-dot": "scroll-dot 1.8s ease-out infinite",
      },
    },
  },
  plugins: [],
};
