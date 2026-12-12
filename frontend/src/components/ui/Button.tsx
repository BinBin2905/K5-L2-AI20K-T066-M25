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
      "border-accent bg-accent text-accent-fg hover:brightness-110",
    secondary:
      "border-border-strong bg-surface text-fg hover:bg-surface-2",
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
