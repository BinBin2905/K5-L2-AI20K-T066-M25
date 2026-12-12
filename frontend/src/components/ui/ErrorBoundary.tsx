// ErrorBoundary — bắt lỗi render, không cho màn hình trắng.
import React from "react";
import { Icon } from "./Icon";

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  override state: { error: Error | null } = { error: null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  override componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error("Render error:", error, info);
  }
  override render() {
    if (this.state.error) {
      return (
        <div className="m-2 rounded-xl border border-danger/25 bg-danger/[0.05] p-6">
          <div className="flex items-center gap-2 text-danger">
            <Icon name="alert" size={18} />
            <h2 className="text-[15px] font-semibold">
              Có lỗi xảy ra khi render
            </h2>
          </div>
          <pre className="mt-3 whitespace-pre-wrap rounded-md border border-border bg-bg/60 p-3 font-mono text-xs text-fg-dim">
            {this.state.error.message}
          </pre>
          <button
            type="button"
            onClick={() => this.setState({ error: null })}
            className="mt-3 text-xs font-medium text-accent hover:underline"
          >
            Thử hiển thị lại
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
