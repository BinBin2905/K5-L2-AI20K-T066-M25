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
    <div className={`overflow-auto border border-border rounded ${className}`}>
      <table className="w-full text-xs">{children}</table>
    </div>
  );
}
export function THead({ children }: { children: React.ReactNode }) {
  return (
    <thead className="bg-surface-2 text-muted sticky top-0">{children}</thead>
  );
}
export function TR({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <tr className={`border-b border-border ${className}`}>{children}</tr>;
}
export function TH({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <th className={`text-left px-2 py-1.5 font-medium ${className}`}>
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
  return <td className={`px-2 py-1.5 ${className}`}>{children}</td>;
}
