import { Icon } from "./Icon";

type Props = {
  steps: string[];
  stage: number;
  state: "active" | "waiting" | "done" | "stopped";
  title?: string;
  detail?: string;
};

export function ProcessSteps({ steps, stage, state, title = "Quy trình", detail }: Props) {
  const long = steps.length > 4;
  const color = { active: "text-accent", waiting: "text-warn", done: "text-ok", stopped: "text-danger" }[state];
  return <div className="min-w-0 rounded-lg border border-border bg-surface p-3">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs font-medium">
      <span>{title}</span>
      <span role="status" className={color}>{state === "stopped" ? "Dừng tại " : ""}{steps[stage]}</span>
    </div>
    <ol aria-label={title} className={`grid py-1 text-xs leading-tight ${long ? "sm:grid-flow-col sm:auto-cols-fr sm:text-center" : "grid-flow-col auto-cols-fr text-center"}`}>
      {steps.map((label, i) => {
        const done = i < stage || state === "done";
        const current = i === stage && !done;
        return <li key={label} aria-current={current ? "step" : undefined}
          className={`relative min-w-0 ${long ? "max-sm:flex max-sm:items-center max-sm:gap-3 max-sm:py-1.5" : ""} ${done ? "text-ok" : current ? color : "text-muted"}`}>
          {i > 0 && <span className={`absolute ${long ? "max-sm:bottom-1/2 max-sm:left-3 max-sm:h-full max-sm:border-l sm:top-3 sm:right-1/2 sm:w-full sm:border-t" : "top-3 right-1/2 w-full border-t"} ${i <= stage ? "border-ok" : "border-border"}`} />}
          <span aria-hidden="true" className={`relative z-10 ${long ? "sm:mx-auto sm:mb-1.5" : "mx-auto mb-1.5"} grid size-6 place-items-center rounded-full border border-current bg-surface font-mono ${current ? "ring-4 ring-current/10" : ""}`}>
            {done ? <Icon name="check" size={14}/> : current && state === "stopped" ? <Icon name="x" size={13}/> :
              current && state === "active" ? <span className="size-3 rounded-full border-2 border-current border-t-transparent motion-safe:animate-spin"/> : i+1}
          </span>
          {done && <span className="sr-only">Đã xong · </span>}
          <span className="block px-0.5 [overflow-wrap:anywhere]">{label}</span>
        </li>;
      })}
    </ol>
    {detail && <p className="mt-3 border-t border-border pt-2.5 text-xs leading-relaxed text-fg-dim">{detail}</p>}
  </div>;
}
