// 5 bước ở đầu trang Benchmark, tô bước hiện tại theo trạng thái thật.
import { Link } from "react-router-dom";
import { useModels, useUploads, useJobs } from "../../hooks/useQueries";
import { WORKFLOW_STEPS } from "../../content/glossary";
import { Icon } from "./Icon";

export function WorkflowStepper() {
  const images = useUploads("images", null);
  const gt = useUploads("gt", null);
  const models = useModels();
  const jobs = useJobs({ status: "done", limit: 5 });

  const hasUploads =
    (images.data?.length ?? 0) > 0 && (gt.data?.length ?? 0) > 0;
  const hasModels = (models.data?.models?.length ?? 0) > 0;
  const hasDoneJob = (jobs.data?.items.length ?? 0) > 0;

  // Xác định bước hiện tại (1..5). Bước 4,5 không tự detect được — mặc định là info.
  let current = 0;
  if (!hasUploads) current = 0;
  else if (!hasModels) current = 1;
  else if (!hasDoneJob) current = 2;
  else current = 3; // bước 4 (train ngoài hệ thống) — info

  const doneCount = WORKFLOW_STEPS.filter(
    (_, i) => i < current || (i === 2 && hasDoneJob),
  ).length;

  return (
    <div className="overflow-hidden rounded-[22px] border border-border/80 bg-surface/[0.88] shadow-card">
      <div className="flex items-center justify-between border-b border-border/70 px-5 py-3">
        <span className="eyebrow">Tiến độ quy trình</span>
        <span className="font-mono text-[11px] text-muted">
          <span className="text-fg-dim">{doneCount}</span>/{WORKFLOW_STEPS.length} hoàn tất
        </span>
      </div>
      <ol className="grid md:grid-cols-5">
        {WORKFLOW_STEPS.map((s, i) => {
          const isCurrent = i === current;
          const isDone = i < current || (i === 2 && hasDoneJob);
          const isLast = i === WORKFLOW_STEPS.length - 1;

          const node = isDone ? (
            <span className="grid h-6 w-6 place-items-center rounded-full bg-ok/15 text-ok ring-1 ring-ok/40">
              <Icon name="check" size={13} strokeWidth={2.4} />
            </span>
          ) : isCurrent ? (
            <span className="relative grid h-6 w-6 place-items-center rounded-full bg-accent font-mono text-[11px] font-semibold text-accent-fg">
              <span className="absolute inset-0 rounded-full bg-accent/50 animate-ping-slow" />
              <span className="relative">{i + 1}</span>
            </span>
          ) : (
            <span className="grid h-6 w-6 place-items-center rounded-full bg-surface-2 font-mono text-[11px] text-muted ring-1 ring-border-strong">
              {i + 1}
            </span>
          );

          const inner = (
            <div
              className={`relative h-full px-5 py-4 transition-colors ${
                isCurrent ? "bg-accent/[0.04]" : ""
              } ${s.link ? "group-hover:bg-fg/[0.03]" : ""}`}
            >
              {isCurrent && (
                <span className="absolute inset-x-0 top-0 h-[2px] bg-accent" />
              )}
              <div className="mb-2.5 flex items-center gap-2">
                {node}
                {/* đường nối sang bước kế */}
                {!isLast && (
                  <span
                    className={`hidden h-px flex-1 md:block ${
                      isDone ? "bg-ok/40" : "bg-border-strong"
                    }`}
                  />
                )}
              </div>
              <div
                className={`flex items-center gap-1 text-[13px] font-semibold ${
                  isCurrent ? "text-accent" : isDone ? "text-fg" : "text-fg-dim"
                }`}
              >
                {s.label}
                {s.link && (
                  <Icon
                    name="chevron-right"
                    size={13}
                    className="opacity-0 transition-all duration-200 group-hover:translate-x-0.5 group-hover:opacity-70"
                  />
                )}
              </div>
              <div className="mt-1 text-xs leading-relaxed text-muted">
                {s.detail}
              </div>
              {s.example && (
                <div className="mt-1.5 text-[11px] text-muted/80">
                  Ví dụ: {s.example}
                </div>
              )}
            </div>
          );
          return (
            <li
              key={i}
              className={`border-border/70 ${!isLast ? "border-b md:border-b-0 md:border-r" : ""}`}
            >
              {s.link ? (
                <Link to={s.link} className="group block h-full">
                  {inner}
                </Link>
              ) : (
                <div className="h-full">{inner}</div>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
