// ErrorBoundary — bắt lỗi render, không cho màn hình trắng.
import React from "react";

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  state: { error: Error | null } = { error: null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error("Render error:", error, info);
  }
  render() {
    if (this.state.error) {
      return (
        <div className="p-6 text-danger">
          <h2 className="text-lg font-semibold">Có lỗi xảy ra khi render</h2>
          <pre className="mt-2 text-xs whitespace-pre-wrap opacity-80">
            {this.state.error.message}
          </pre>
        </div>
      );
    }
    return this.props.children;
  }
}
