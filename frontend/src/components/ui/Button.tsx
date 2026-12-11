// Button cơ bản: variant, size. Bo tròn dạng viên thuốc.
// - primary: hover nổi lên + quầng sáng, chữ cuộn lên thay bằng bản sao từ dưới.
// - secondary/danger: hover có vệt sáng lướt ngang (btn-sheen).
// - mọi nút: nhấn thì co nhẹ.
import React from "react";

type Props = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "sm" | "md";
};

export function Button({
  variant = "secondary",
  size = "md",
  className = "",
  type = "button",
  children,
  ...rest
}: Props) {
  const base =
    "group/btn relative isolate inline-flex select-none items-center justify-center overflow-hidden whitespace-nowrap rounded-full border font-medium " +
    "transition-[background-color,border-color,color,box-shadow,transform] duration-300 ease-out-expo " +
    "active:scale-[0.97] disabled:pointer-events-none disabled:opacity-40";
  const gap = size === "sm" ? "gap-1.5" : "gap-2";
  const sizes = size === "sm" ? "h-8 px-3.5 text-xs" : "h-10 px-5 text-[13px]";
  const variants: Record<string, string> = {
    primary:
      "border-accent bg-accent text-accent-fg " +
      "shadow-[inset_0_1px_0_rgb(255_255_255/0.45),0_8px_22px_-12px_rgb(var(--accent)/0.55)] " +
      "hover:-translate-y-px hover:shadow-[inset_0_1px_0_rgb(255_255_255/0.45),0_0_0_4px_rgb(var(--accent)/0.12),0_16px_34px_-12px_rgb(var(--accent)/0.6)]",
    secondary:
      "btn-sheen border-fg/[0.14] bg-surface-3/60 text-fg shadow-[inset_0_1px_0_rgb(var(--fg)/0.07)] " +
      "hover:-translate-y-px hover:border-fg/30 hover:bg-surface-3",
    danger:
      "btn-sheen border-danger/30 bg-danger/10 text-danger hover:-translate-y-px hover:border-danger/60 hover:bg-danger/[0.16]",
    ghost:
      "border-transparent bg-transparent text-fg-dim hover:bg-fg/[0.06] hover:text-fg",
  };

  const content =
    variant === "primary" ? (
      <span className="relative inline-flex overflow-hidden py-px">
        <span
          className={`inline-flex items-center ${gap} transition-transform duration-500 ease-out-expo group-hover/btn:-translate-y-[120%]`}
        >
          {children}
        </span>
        <span
          aria-hidden="true"
          className={`absolute inset-0 inline-flex translate-y-[120%] items-center justify-center ${gap} transition-transform duration-500 ease-out-expo group-hover/btn:translate-y-0`}
        >
          {children}
        </span>
      </span>
    ) : (
      children
    );

  return (
    <button
      type={type}
      {...rest}
      className={`${base} ${gap} ${sizes} ${variants[variant]} ${className}`}
    >
      {content}
    </button>
  );
}
