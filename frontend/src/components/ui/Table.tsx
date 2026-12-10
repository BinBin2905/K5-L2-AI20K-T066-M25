// Table tối giản.
import React from "react";

export function Table({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`overflow-auto rounded-lg border border-border bg-surface-2/20 ${className}`}
    >
      <table className="w-full border-collapse text-[12.5px]">{children}</table>
    </div>
  );
}
export function THead({ children }: { children: React.ReactNode }) {
  return (
    <thead className="sticky top-0 z-[1] bg-surface-2 text-[11px] uppercase tracking-[0.06em] text-muted [&_tr]:border-b [&_tr]:border-border">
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
      className={`border-b border-border/70 transition-colors last:border-b-0 [tbody_&]:hover:bg-surface-3/40 ${className}`}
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
      className={`whitespace-nowrap px-3 py-2 text-left font-medium ${className}`}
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
    <td className={`px-3 py-2 align-middle text-fg-dim ${className}`}>
      {children}
    </td>
  );
}
