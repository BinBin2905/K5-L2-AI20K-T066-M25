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
  ...rest
}: Props) {
  const base =
    "inline-flex items-center justify-center rounded-md border font-medium transition disabled:opacity-50 disabled:cursor-not-allowed";
  const sizes =
    size === "sm" ? "text-xs px-2 py-1 gap-1" : "text-sm px-3 py-1.5 gap-2";
  const variants: Record<string, string> = {
    primary: "bg-accent text-black border-accent hover:brightness-110",
    secondary: "bg-surface-2 text-fg border-border hover:bg-border",
    danger: "bg-danger text-white border-danger hover:brightness-110",
    ghost: "bg-transparent text-fg border-transparent hover:bg-surface-2",
  };
  return (
    <button
      {...rest}
      className={`${base} ${sizes} ${variants[variant]} ${className}`}
    />
  );
}
