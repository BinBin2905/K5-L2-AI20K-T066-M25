// Dòng chữ xám nhỏ dưới ô nhập/nút.
import React from "react";

export function HintText({
  children,
  tone = "muted",
}: {
  children: React.ReactNode;
  tone?: "muted" | "warn";
}) {
  return (
    <div
      className={`mt-1 text-[11px] ${tone === "warn" ? "text-warn" : "text-muted"}`}
    >
      {children}
    </div>
  );
}
