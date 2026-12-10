// Dòng chữ xám nhỏ dưới ô nhập/nút.
import React from "react";
import { Icon } from "./Icon";

export function HintText({
  children,
  tone = "muted",
}: {
  children: React.ReactNode;
  tone?: "muted" | "warn";
}) {
  if (tone === "warn") {
    return (
      <div className="mt-1.5 flex items-center gap-1.5 text-[11.5px] text-warn">
        <Icon name="info" size={13} />
        <span>{children}</span>
      </div>
    );
  }
  return <div className="mt-1.5 text-[11.5px] text-muted">{children}</div>;
}
