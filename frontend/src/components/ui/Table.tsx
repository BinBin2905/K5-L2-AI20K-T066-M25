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
      className={`overflow-auto rounded-2xl border border-border/80 bg-surface-2/20 ${className}`}
    >
      <table className="w-full border-collapse text-[12.5px]">{children}</table>
    </div>
  );
}
export function THead({ children }: { children: React.ReactNode }) {
  return (
    <thead className="sticky top-0 z-[1] bg-surface-2 text-[10.5px] uppercase tracking-[0.1em] text-muted [&_tr]:border-b [&_tr]:border-border">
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
      className={`border-b border-border/70 transition-colors last:border-b-0 [tbody_&]:hover:bg-fg/[0.03] ${className}`}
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
      className={`whitespace-nowrap px-3.5 py-2.5 text-left font-medium ${className}`}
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
    <td className={`px-3.5 py-2.5 align-middle text-fg-dim ${className}`}>
      {children}
    </td>
  );
}
