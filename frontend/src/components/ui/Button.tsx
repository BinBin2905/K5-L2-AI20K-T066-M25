// Button cơ bản: variant, size.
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
  ...rest
}: Props) {
  const base =
    "relative inline-flex select-none items-center justify-center whitespace-nowrap rounded-md border font-medium " +
    "transition-[background-color,border-color,color,box-shadow,transform,filter] duration-150 ease-out " +
    "active:translate-y-px disabled:pointer-events-none disabled:opacity-40";
  const sizes =
    size === "sm"
      ? "h-7 gap-1.5 px-2.5 text-xs"
      : "h-9 gap-2 px-3.5 text-[13px]";
  const variants: Record<string, string> = {
    primary:
      "border-accent bg-accent text-accent-fg shadow-[inset_0_1px_0_rgb(255_255_255/0.35),0_1px_2px_rgb(0_0_0/0.4)] hover:brightness-110 hover:shadow-[inset_0_1px_0_rgb(255_255_255/0.35),0_0_0_3px_rgb(var(--accent)/0.15)]",
    secondary:
      "border-border-strong bg-surface-3 text-fg shadow-[inset_0_1px_0_rgb(255_255_255/0.04)] hover:border-muted/50 hover:bg-border-strong/50",
    danger:
      "border-danger/30 bg-danger/10 text-danger hover:border-danger/60 hover:bg-danger/20",
    ghost:
      "border-transparent bg-transparent text-fg-dim hover:bg-surface-3 hover:text-fg",
  };
  return (
    <button
      type={type}
      {...rest}
      className={`${base} ${sizes} ${variants[variant]} ${className}`}
    />
  );
}
