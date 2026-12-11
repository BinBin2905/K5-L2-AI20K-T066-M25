// Logo: khung bounding-box với góc đánh dấu — gợi ý pre-annotation.
export function BrandMark({ size = 30 }: { size?: number }) {
  return (
    <span
      className="relative grid shrink-0 place-items-center rounded-[34%] bg-accent text-accent-fg shadow-[inset_0_1px_0_rgb(255_255_255/0.5),0_6px_16px_-6px_rgb(var(--accent)/0.45)]"
      style={{ width: size, height: size }}
    >
      <svg
        width={size * 0.6}
        height={size * 0.6}
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={2.4}
        strokeLinecap="round"
        aria-hidden="true"
      >
        <path d="M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5" />
        <rect x="8" y="8" width="8" height="8" rx="2" strokeWidth={2} />
      </svg>
    </span>
  );
}
