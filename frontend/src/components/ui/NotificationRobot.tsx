import { useEffect, useRef, useState, type ReactNode } from "react";
import type { RobotState } from "../../lib/mascotState";
import { RobotMascot } from "../RobotMascot";

export type RobotPosition = { right: number; bottom: number };
export function NotificationRobot({ size, position, move, state, children }: {
  size: number;
  position: RobotPosition;
  move: (position: RobotPosition) => void;
  state: RobotState;
  children: ReactNode;
}) {
  const viewport = () => ({ width: window.innerWidth, height: window.innerHeight });
  const [screen, setScreen] = useState(viewport);
  const [preview, setPreview] = useState<RobotPosition | null>(null);
  const drag = useRef<{ id: number; x: number; y: number; origin: RobotPosition; latest: RobotPosition }>(null);
  const frame = useRef<number | null>(null);
  useEffect(() => {
    const resize = () => setScreen(viewport());
    window.addEventListener("resize", resize);
    return () => {
      window.removeEventListener("resize", resize);
      if (frame.current !== null) cancelAnimationFrame(frame.current);
    };
  }, []);
  const width = Math.min(300, screen.width - 16);
  const bounds = (p: RobotPosition) => ({
    right: Math.max(8, Math.min(p.right, screen.width - width - 8)),
    bottom: Math.max(8, Math.min(p.bottom, screen.height - size - 24)),
  });
  const current = bounds(position);
  const point = (start: NonNullable<typeof drag.current>, x: number, y: number) =>
    bounds({ right: start.origin.right + start.x - x, bottom: start.origin.bottom + start.y - y });

  function finish(id: number, end?: RobotPosition) {
    const start = drag.current;
    if (!start || start.id !== id) return;
    drag.current = null;
    if (frame.current !== null) cancelAnimationFrame(frame.current);
    frame.current = null;
    setPreview(null);
    const next = end ?? bounds(start.latest);
    if (next.right !== current.right || next.bottom !== current.bottom) move(next);
  }

  return (
    <aside aria-label="Thông báo robot" className="pointer-events-none fixed z-[100] flex flex-col items-end gap-2"
      style={{ ...current, width, maxHeight: `calc(100dvh - ${current.bottom + 8}px)`,
        transform: preview ? `translate3d(${current.right - preview.right}px, ${current.bottom - preview.bottom}px, 0)` : undefined,
        willChange: preview ? "transform" : undefined }}>
      <div aria-live="polite" className="min-h-0 w-full space-y-2 overflow-y-auto">{children}</div>
      <button type="button" aria-label="Di chuyển robot thông báo" title="Kéo hoặc dùng phím mũi tên để di chuyển"
        className="pointer-events-auto touch-none select-none cursor-grab rounded-2xl border border-border-strong bg-surface-2/95 p-1 shadow-pop backdrop-blur active:cursor-grabbing"
        onPointerDown={(event) => {
          if (event.button !== 0 || drag.current) return;
          event.currentTarget.setPointerCapture(event.pointerId);
          drag.current = { id: event.pointerId, x: event.clientX, y: event.clientY, origin: current, latest: current };
          setPreview(current);
        }}
        onPointerMove={(event) => {
          const start = drag.current;
          if (!start || start.id !== event.pointerId) return;
          start.latest = point(start, event.clientX, event.clientY);
          if (frame.current !== null) return;
          frame.current = requestAnimationFrame(() => {
            frame.current = null;
            if (drag.current) setPreview(drag.current.latest);
          });
        }}
        onPointerUp={(event) => {
          const start = drag.current;
          if (start?.id === event.pointerId) finish(event.pointerId, point(start, event.clientX, event.clientY));
        }}
        onPointerCancel={(event) => finish(event.pointerId)}
        onLostPointerCapture={(event) => finish(event.pointerId)}
        onKeyDown={(event) => {
          if (drag.current) return;
          const direction: Record<string, [number, number]> = {
            ArrowLeft: [16, 0], ArrowRight: [-16, 0], ArrowUp: [0, 16], ArrowDown: [0, -16],
          };
          const offset = direction[event.key];
          if (!offset) return;
          event.preventDefault();
          move(bounds({ right: current.right + offset[0], bottom: current.bottom + offset[1] }));
        }}>
        <RobotMascot state={state} size={size} />
      </button>
    </aside>
  );
}

