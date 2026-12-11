// Hero đầu trang: viên nhãn bước · tiêu đề lớn nét mảnh hiện dần từng chữ · mô tả ·
// vùng phụ (right) · dòng gợi ý "cuộn xuống" có biểu tượng chuột (bấm để cuộn tới nội dung).
import React, { useRef } from "react";

export function PageHeader({
  step,
  title,
  description,
  right,
}: {
  step?: string;
  title: string;
  description?: React.ReactNode;
  right?: React.ReactNode;
}) {
  const ref = useRef<HTMLElement>(null);
  const words = title.split(" ");

  function scrollToContent() {
    const el = ref.current;
    if (!el) return;
    const top = el.getBoundingClientRect().bottom + window.scrollY - 88;
    window.scrollTo({ top, behavior: "smooth" });
  }

  return (
    <header
      ref={ref}
      className="relative flex flex-col items-center px-2 pb-2 pt-8 text-center sm:pt-14"
    >
      {step && (
        <span className="pill animate-fade-up">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inset-0 rounded-full bg-fg/60 animate-ping-slow" />
            <span className="relative h-1.5 w-1.5 rounded-full bg-fg" />
          </span>
          {step}
        </span>
      )}

      <h1
        aria-label={title}
        className="mt-6 text-[44px] font-light leading-[1.05] tracking-[-0.045em] sm:text-[68px]"
      >
        {words.map((w, i) => (
          <span
            key={i}
            aria-hidden="true"
            className="text-sheen inline-block pb-[0.08em] animate-blur-in"
            style={{ animationDelay: `${90 + i * 120}ms` }}
          >
            {w}
            {i < words.length - 1 ? " " : ""}
          </span>
        ))}
      </h1>

      {description && (
        <p className="mt-3 max-w-xl text-[14px] leading-relaxed text-muted text-balance animate-fade-up [animation-delay:220ms]">
          {description}
        </p>
      )}

      {right && (
        <div className="mt-6 flex flex-wrap items-center justify-center gap-2 animate-fade-up [animation-delay:320ms]">
          {right}
        </div>
      )}

      <div className="mt-9 hidden w-full max-w-lg items-center gap-4 text-[11.5px] text-muted animate-fade-in [animation-delay:600ms] sm:flex">
        <span>Cuộn xuống</span>
        <span className="h-px flex-1 bg-gradient-to-r from-transparent to-fg/20" />
        <button
          type="button"
          onClick={scrollToContent}
          aria-label="Cuộn tới nội dung"
          title="Cuộn tới nội dung"
          className="flex h-[26px] w-[17px] shrink-0 justify-center rounded-full border border-fg/30 pt-[5px] transition-[border-color,transform] duration-300 hover:-translate-y-0.5 hover:border-fg/70"
        >
          <span className="h-[5px] w-[3px] rounded-full bg-fg/80 animate-scroll-dot" />
        </button>
        <span className="h-px flex-1 bg-gradient-to-l from-transparent to-fg/20" />
        <span>để bắt đầu</span>
      </div>
    </header>
  );
}
