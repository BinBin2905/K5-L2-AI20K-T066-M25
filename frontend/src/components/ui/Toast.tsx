import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { subscribeEvents, type EventProgress } from "../../api/events";
import type { RobotState } from "../../lib/mascotState";
import { Icon } from "./Icon";
import { SvgStatus } from "./SvgStatus";
import { Modal } from "./Modal";
import { NotificationRobot, type RobotPosition } from "./NotificationRobot";

type Tone = "info" | "error" | "ok";
type Item = { id: string; message: string; state: RobotState; tone: Tone; progress?: EventProgress };
type Settings = { robot: boolean; size: number; position: RobotPosition };
type Context = {
  push: (message: string, tone?: Tone) => void;
  report: (id: string, message: string, state: RobotState, progress?: EventProgress, fromServer?: boolean) => void;
  openSettings: () => void;
};

const ToastCtx = createContext<Context>({
  push: () => undefined, report: () => undefined,
  openSettings: () => undefined,
});
// eslint-disable-next-line react-refresh/only-export-components
export const useToast = () => useContext(ToastCtx);

const storageKey = "notification-robot";
const home = { right: 16, bottom: 16 };
const defaults: Settings = { robot: false, size: 72, position: home };
const tones: Record<Tone, string> = {
  info: "text-accent", error: "text-danger", ok: "text-ok",
};

function readSettings(): Settings {
  try {
    const saved: Partial<Settings> | null = JSON.parse(localStorage.getItem(storageKey) ?? "null");
    if (!saved) return defaults;
    const position = saved.position;
    return {
      robot: saved.robot !== false,
      size: typeof saved.size === "number" ? Math.min(112, Math.max(48, saved.size)) : defaults.size,
      position: position && Number.isFinite(position.right) && Number.isFinite(position.bottom) ? position : home,
    };
  } catch { return defaults; }
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Item[]>([]);
  const [settings, setSettings] = useState(readSettings);
  const [open, setOpen] = useState(false);
  const timers = useRef(new Map<string, number>());
  const sequence = useRef(0);
  const settled = useRef(new Map<string, { state: RobotState; server: boolean }>());

  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(settings)); } catch { /* Storage can be unavailable. */ }
  }, [settings]);

  const dismiss = useCallback((id: string) => {
    window.clearTimeout(timers.current.get(id));
    timers.current.delete(id);
    setItems((current) => current.filter((item) => item.id !== id));
  }, []);
  const report = useCallback((id: string, message: string, state: RobotState, progress?: EventProgress, fromServer = false) => {
    const tone = state === "failed" ? "error" : state === "done" ? "ok" : "info";
    const pending = state === "queued" || state === "running";
    const previous = settled.current.get(id);
    if (previous && (pending || previous.server || previous.state === state)) return;
    if (!pending && !id.startsWith("toast:")) {
      settled.current.set(id, { state, server: fromServer });
      if (settled.current.size > 300) {
        const oldest = settled.current.keys().next().value;
        if (oldest) settled.current.delete(oldest);
      }
    }
    window.clearTimeout(timers.current.get(id));
    if (pending) timers.current.delete(id);
    else timers.current.set(id, window.setTimeout(() => dismiss(id), 5000));
    setItems((current) => [...current.filter((item) => item.id !== id), { id, message, tone, state, progress }]);
  }, [dismiss]);
  const push = useCallback((message: string, tone: Tone = "info") => {
    report(`toast:${++sequence.current}`, message, tone === "error" ? "failed" : tone === "ok" ? "done" : "idle");
  }, [report]);
  useEffect(() => subscribeEvents(report), [report]);
  const openSettings = useCallback(() => setOpen(true), []);
  const move = useCallback((position: RobotPosition) => {
    setSettings((current) => ({ ...current, position }));
  }, []);
  const context = useMemo(() => ({ push, report, openSettings }), [openSettings, push, report]);
  const pending = items.find(({ state }) => state === "running") ?? items.find(({ state }) => state === "queued");
  const notices = items.map(({ id, tone, state, message, progress }) => (
    <div key={id} role={tone === "error" ? "alert" : "status"}
      className="pointer-events-auto flex items-start gap-2 rounded-lg border border-border-strong bg-surface-2/95 p-3 text-sm text-fg shadow-pop backdrop-blur">
      {state !== "running" || (progress?.progress == null && progress?.eta_seconds == null)
        ? <SvgStatus state={state} className={`mt-0.5 shrink-0 ${tones[tone]}`} /> : null}
      <div className="min-w-0 flex-1 break-words">
        <p>{message}</p>
        {state === "running" && progress?.progress != null && <progress aria-label="Tiến độ" max={100} value={progress.progress}
          className="mt-1 h-1.5 w-full accent-[rgb(var(--accent))]" />}
        {state === "running" && (progress?.eta_seconds != null || progress?.progress != null) && <p className="text-xs text-muted">
          {progress.progress != null ? `${Math.round(progress.progress)}%` : ""}
          {progress.eta_seconds != null ? ` · Còn khoảng ${progress.eta_seconds} giây` : ""}
        </p>}
      </div>
      {state !== "running" && state !== "queued" && <button type="button" aria-label="Đóng thông báo"
        className="shrink-0 rounded p-1 text-muted hover:bg-surface-3" onClick={() => dismiss(id)}><Icon name="x" size={13} /></button>}
    </div>
  ));

  return (
    <ToastCtx.Provider value={context}>
      {children}
      {settings.robot
        ? <NotificationRobot size={settings.size} position={settings.position} move={move}
            state={pending?.state ?? items.at(-1)?.state ?? "idle"}>{notices}</NotificationRobot>
        : <div aria-label="Thông báo toast" aria-live="polite"
            className="pointer-events-none fixed bottom-4 right-4 z-[100] w-[340px] max-w-[calc(100vw-2rem)] max-h-[70dvh] space-y-2 overflow-y-auto">{notices}</div>}
      <Modal title="Cài đặt thông báo" open={open} onClose={() => setOpen(false)}>
        <div className="space-y-4">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={settings.robot}
              onChange={(e) => setSettings((current) => ({ ...current, robot: e.target.checked }))} />
            Dùng robot thông báo
          </label>
          <label className="block">Kích thước robot ({settings.size} px)
            <input type="range" aria-label="Kích thước robot" min={48} max={112} step={8} value={settings.size}
              disabled={!settings.robot} className="block w-full"
              onChange={(e) => setSettings((current) => ({ ...current, size: Number(e.target.value) }))} />
          </label>
          <button type="button" className="rounded border border-border px-3 py-2 text-sm" disabled={!settings.robot}
            onClick={() => move(home)}>Đặt lại vị trí</button>
        </div>
      </Modal>
    </ToastCtx.Provider>
  );
}
