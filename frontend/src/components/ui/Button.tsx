// Button cơ bản: variant, size. Bo góc vừa, hover đổi nền, nhấn thì co rất nhẹ.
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
    "relative inline-flex select-none items-center justify-center whitespace-nowrap border font-medium " +
    "transition-[background-color,border-color,color,box-shadow,transform] duration-150 ease-out " +
    "active:scale-[0.98] disabled:pointer-events-none disabled:opacity-45";
  const sizes =
    size === "sm"
      ? "h-7 gap-1.5 rounded-md px-2.5 text-xs"
      : "h-8 gap-2 rounded-lg px-3 text-[13px]";
  const variants: Record<string, string> = {
    primary:
      "border-transparent bg-accent text-accent-fg shadow-[inset_0_1px_0_rgb(255_255_255/0.14)] hover:bg-accent/90",
    secondary:
      "border-border-strong bg-surface-2 text-fg hover:border-muted/50 hover:bg-surface-3",
    danger:
      "border-danger/30 bg-danger/10 text-danger hover:border-danger/50 hover:bg-danger/15",
    ghost:
      "border-transparent bg-transparent text-fg-dim hover:bg-fg/[0.06] hover:text-fg",
  };

  return (
    <button
      type={type}
      {...rest}
      className={`${base} ${sizes} ${variants[variant]} ${className}`}
    >
      {children}
    </button>
  );
}
