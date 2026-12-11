// Toast tối giản — auto dismiss sau 5s, có thanh thời gian.
import React, { createContext, useCallback, useContext, useState } from "react";
import { Icon, type IconName } from "./Icon";

type Toast = { id: number; message: string; tone: "info" | "error" | "ok" };
type Ctx = { push: (message: string, tone?: Toast["tone"]) => void };

const ToastCtx = createContext<Ctx>({ push: () => undefined });
// The hook shares the provider's context; keeping both exports together avoids a second context module.
// eslint-disable-next-line react-refresh/only-export-components
export const useToast = () => useContext(ToastCtx);

const TONE: Record<
  Toast["tone"],
  { icon: IconName; text: string; bar: string }
> = {
  info: { icon: "info", text: "text-accent-2", bar: "bg-accent-2" },
  ok: { icon: "check", text: "text-ok", bar: "bg-ok" },
  error: { icon: "alert", text: "text-danger", bar: "bg-danger" },
};

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const dismiss = useCallback(
    (id: number) => setItems((s) => s.filter((t) => t.id !== id)),
    [],
  );
  const push = useCallback(
    (message: string, tone: Toast["tone"] = "info") => {
      const id = Date.now() + Math.random();
      setItems((s) => [...s, { id, message, tone }]);
      setTimeout(() => dismiss(id), 5000);
    },
    [dismiss],
  );
  return (
    <ToastCtx.Provider value={{ push }}>
      {children}
      <div
        className="pointer-events-none fixed bottom-5 right-5 z-[100] flex w-[360px] max-w-[calc(100vw-2.5rem)] flex-col gap-2"
        aria-live="polite"
      >
        {items.map((t) => {
          const tone = TONE[t.tone];
          return (
            <div
              key={t.id}
              role={t.tone === "error" ? "alert" : "status"}
              className="pointer-events-auto relative overflow-hidden rounded-2xl border border-fg/[0.12] bg-surface-2/90 shadow-pop backdrop-blur-xl animate-toast-in"
            >
              <div className="flex items-start gap-2.5 py-3.5 pl-4 pr-2.5">
                <Icon
                  name={tone.icon}
                  size={16}
                  className={`mt-px ${tone.text}`}
                />
                <div className="min-w-0 flex-1 break-words text-[13px] leading-snug text-fg">
                  {t.message}
                </div>
                <button
                  type="button"
                  onClick={() => dismiss(t.id)}
                  aria-label="Đóng thông báo"
                  className="grid h-6 w-6 shrink-0 place-items-center rounded-full text-muted transition-colors hover:bg-fg/[0.08] hover:text-fg"
                >
                  <Icon name="x" size={13} />
                </button>
              </div>
              <span
                className={`absolute bottom-0 left-0 h-[2px] w-full origin-left opacity-70 animate-toast-timer ${tone.bar}`}
              />
            </div>
          );
        })}
      </div>
    </ToastCtx.Provider>
  );
}
