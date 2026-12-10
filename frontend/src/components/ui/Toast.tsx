// Toast tối giản — 1 message, auto dismiss.
import React, { createContext, useCallback, useContext, useState } from "react";

type Toast = { id: number; message: string; tone: "info" | "error" | "ok" };
type Ctx = { push: (message: string, tone?: Toast["tone"]) => void };

const ToastCtx = createContext<Ctx>({ push: () => undefined });
// The hook shares the provider's context; keeping both exports together avoids a second context module.
// eslint-disable-next-line react-refresh/only-export-components
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((message: string, tone: Toast["tone"] = "info") => {
    const id = Date.now() + Math.random();
    setItems((s) => [...s, { id, message, tone }]);
    setTimeout(() => setItems((s) => s.filter((t) => t.id !== id)), 5000);
  }, []);
  return (
    <ToastCtx.Provider value={{ push }}>
      {children}
      <div className="fixed bottom-4 right-4 space-y-2 z-[100]">
        {items.map((t) => (
          <div
            key={t.id}
            className={`px-3 py-2 rounded border text-sm shadow ${
              t.tone === "error"
                ? "bg-[#2a0c0c] border-danger text-danger"
                : t.tone === "ok"
                  ? "bg-[#0b2a1a] border-ok text-ok"
                  : "bg-surface border-border text-fg"
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
