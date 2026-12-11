import type { RobotState } from "../lib/mascotState";
import { useReducedMotion } from "../hooks/useReducedMotion";

const captions = {
  idle: "Robot sẵn sàng",
  queued: "Robot đang chờ",
  running: "Robot đang xử lý",
  done: "Robot đã hoàn tất",
  failed: "Robot gặp lỗi",
  cancelled: "Robot đã dừng",
};

export function RobotMascot({ state, size = 96 }: { state: RobotState; size?: number }) {
  const motion = !useReducedMotion();
  const working = state === "running" || state === "queued";
  const marks = {
    idle: "M73 72h.01", queued: "M68 72h.01m5 0h.01m5 0h.01",
    running: "M77 68a5 5 0 1 0 1 6m0-7v4h-4",
    done: "m68 72 3 3 7-7", failed: "m69 68 8 8m0-8-8 8",
    cancelled: "M69 68h8v8h-8z",
  };
  const tone = state === "done" ? "text-ok" : state === "failed" ? "text-danger" :
    state === "cancelled" ? "text-muted" : "text-accent";
  return <svg key={state} role="img" aria-label={captions[state]} width={size} height={Math.round(size * 88 / 96)}
    className={`shrink-0 ${tone}`} viewBox="0 0 96 88" fill="none">
    <g>
      {motion && state === "done" && <animateTransform attributeName="transform" type="translate"
        values="0 0;0 -3;0 0" dur=".4s" calcMode="spline" keyTimes="0;.4;1" keySplines=".3 0 .4 1;.4 0 .5 1" />}
      <path d="M48 27V14l7-6M23 36l-9 5v18l9 5m50-28 9 5v18l-9 5" stroke="currentColor" strokeWidth="3" strokeLinejoin="round" />
      {working && <circle cx="56" cy="8" r="7" stroke="currentColor" opacity=".35">
        {motion && <animate attributeName="r" values="5;7;5" dur="1.8s" repeatCount="indefinite" />}
        {motion && <animate attributeName="opacity" values=".55;.2;.55" dur="1.8s" repeatCount="indefinite" />}
      </circle>}
      <circle cx="56" cy="8" r="3.5" fill="currentColor" />
      <path d="M35 24h26l15 12v26L64 74H32L20 62V36z" fill="rgb(var(--surface-3))" stroke="currentColor" strokeWidth="2" />
      <path d="M30 39h36l4 5v13l-5 5H31l-5-5V44z" fill="rgb(var(--bg))" stroke="currentColor" />
      <g stroke="currentColor" strokeWidth="3" strokeLinecap="round">
        {motion && state === "running" && <animateTransform attributeName="transform" type="translate"
          values="-3 0;3 0;-3 0" dur="1.9s" repeatCount="indefinite"
          calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1" />}
        {state === "done" ? <path d="m34 50 4-4 4 4m12 0 4-4 4 4" />
          : state === "failed" ? <path d="m34 47 8 4m12 0 8-4" />
          : <path d="M38 45v7m20-7v7" />}
      </g>
      <path d={state === "failed" ? "M44 57q4-5 8 0" : "M44 55q4 5 8 0"} stroke="currentColor" strokeLinecap="round" />
      <circle cx="73" cy="72" r="12" fill="rgb(var(--bg))" stroke="currentColor" />
      <path d={marks[state]} stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
        pathLength="1" strokeDasharray={state === "done" ? "1" : undefined}>
        {motion && state === "done" && <animate attributeName="stroke-dashoffset" from="1" to="0" dur=".35s" />}
      </path>
    </g>
  </svg>;
}
