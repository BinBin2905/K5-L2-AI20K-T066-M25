// Table tối giản: viền mảnh, đầu bảng dính khi cuộn, hàng sáng nhẹ khi hover.
import React from "react";

export function Table({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`overflow-auto rounded-lg border border-border ${className}`}>
      <table className="w-full border-collapse text-[12.5px]">{children}</table>
    </div>
  );
}
export function THead({ children }: { children: React.ReactNode }) {
  return (
    <thead className="sticky top-0 z-[1] bg-surface-2 text-[11.5px] text-muted [&_tr]:border-b [&_tr]:border-border">
      {children}
    </thead>
  );
}
export function TR({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <tr
      className={`border-b border-border/70 transition-colors duration-150 last:border-b-0 [tbody_&]:hover:bg-fg/[0.025] ${className}`}
    >
      {children}
    </tr>
  );
}
export function TH({
  children,
  className = "",
}: {
  children?: React.ReactNode;
  className?: string;
}) {
  return (
    <th
      className={`h-8 whitespace-nowrap px-3 text-left font-medium ${className}`}
    >
      {children}
    </th>
  );
}
export function TD({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <td className={`h-10 px-3 align-middle text-fg-dim ${className}`}>
      {children}
    </td>
  );
}
