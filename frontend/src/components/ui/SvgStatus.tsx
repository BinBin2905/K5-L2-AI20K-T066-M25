import { useReducedMotion } from "../../hooks/useReducedMotion";
import type { RobotState } from "../../lib/mascotState";

export function SvgStatus({ state, size = 16, className }: {
  state: RobotState;
  size?: number;
  className?: string;
}) {
  const motion = !useReducedMotion();
  return <svg key={state} aria-hidden="true" width={size} height={size} className={className}
    viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    {state === "running" ? <>
      <circle cx="12" cy="12" r="8" opacity=".22" />
      <path d="M12 4a8 8 0 0 1 8 8">
        {motion && <animateTransform attributeName="transform" type="rotate" from="0 12 12" to="360 12 12"
          dur=".8s" repeatCount="indefinite" />}
      </path>
    </> : <>
      <circle cx="12" cy="12" r="8.5" opacity=".45" />
      {state === "queued" ? <path d="M12 7v5l3 2" /> :
        state === "done" ? <path d="m8 12 3 3 5-6" pathLength="1" strokeDasharray="1">
          {motion && <animate attributeName="stroke-dashoffset" from="1" to="0" dur=".32s" />}
        </path> :
        state === "failed" ? <path d="M12 7.5v5M12 16h.01" /> :
        state === "cancelled" ? <rect x="9" y="9" width="6" height="6" rx="1" /> :
        <path d="M12 11v5m0-8h.01" />}
    </>}
  </svg>;
}
