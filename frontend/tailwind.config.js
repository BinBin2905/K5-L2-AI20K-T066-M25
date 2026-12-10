// Tailwind config — theme tối "lab console". Token màu là kênh RGB trong CSS variable
// để dùng được độ trong suốt (vd. bg-accent/10, border-danger/40).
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
        glow: "0 0 0 3px rgb(var(--accent) / 0.18)",
      },
      transitionTimingFunction: {
        "out-expo": "cubic-bezier(0.16, 1, 0.3, 1)",
      },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translateY(6px)" },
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
      },
      animation: {
        "fade-up": "fade-up 420ms cubic-bezier(0.16, 1, 0.3, 1) both",
        "fade-in": "fade-in 200ms ease-out both",
        "scale-in": "scale-in 260ms cubic-bezier(0.16, 1, 0.3, 1) both",
        "slide-in-right": "slide-in-right 320ms cubic-bezier(0.16, 1, 0.3, 1) both",
        "toast-in": "toast-in 280ms cubic-bezier(0.16, 1, 0.3, 1) both",
        shimmer: "shimmer 1.6s linear infinite",
        stripes: "stripes 0.6s linear infinite",
        "ping-slow": "ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite",
        "toast-timer": "toast-timer 5s linear both",
      },
    },
  },
  plugins: [],
};
