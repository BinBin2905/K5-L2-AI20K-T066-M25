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
    <div className="metal-border rounded-xl bg-surface shadow-card">
      <span aria-hidden="true" className="metal-sheen" />
      <div className="flex h-10 items-center justify-between border-b border-border px-4">
        <span className="text-[13px] font-medium text-fg-dim">Tiến độ quy trình</span>
        <span className="flex items-center gap-2.5 text-xs text-muted">
          <span className="hidden h-1 w-24 overflow-hidden rounded-full bg-fg/[0.08] sm:block">
            <span
              className="block h-full rounded-full bg-ok transition-[width] duration-500 ease-out-expo"
              style={{ width: `${(doneCount / WORKFLOW_STEPS.length) * 100}%` }}
            />
          </span>
          <span className="font-mono">
            <span className="text-fg-dim">{doneCount}</span>/{WORKFLOW_STEPS.length}
          </span>
        </span>
      </div>
      <ol className="grid overflow-hidden rounded-b-[11px] md:grid-cols-5">
        {WORKFLOW_STEPS.map((s, i) => {
          const isCurrent = i === current;
          const isDone = i < current || (i === 2 && hasDoneJob);
          const isLast = i === WORKFLOW_STEPS.length - 1;

          const node = isDone ? (
            <span className="grid h-5 w-5 place-items-center rounded-full bg-ok/15 text-ok">
              <Icon name="check" size={12} strokeWidth={2.6} />
            </span>
          ) : isCurrent ? (
            <span className="grid h-5 w-5 place-items-center rounded-full bg-accent font-mono text-[10.5px] font-semibold text-accent-fg ring-4 ring-accent/15">
              {i + 1}
            </span>
          ) : (
            <span className="grid h-5 w-5 place-items-center rounded-full bg-surface-3 font-mono text-[10.5px] text-muted">
              {i + 1}
            </span>
          );

          const inner = (
            <div
              className={`h-full px-4 py-3 transition-colors duration-150 ${
                s.link ? "group-hover:bg-fg/[0.025]" : ""
              }`}
              title={s.example ? `Ví dụ: ${s.example}` : undefined}
            >
              <div className="mb-2 flex items-center gap-2">
                {node}
                {/* đường nối sang bước kế */}
                {!isLast && (
                  <span
                    className={`hidden h-px flex-1 md:block ${
                      isDone ? "bg-ok/35" : "bg-border-strong"
                    }`}
                  />
                )}
              </div>
              <div
                className={`flex items-center gap-1 text-[13px] font-medium ${
                  isCurrent ? "text-fg" : isDone ? "text-fg-dim" : "text-muted"
                }`}
              >
                {s.label}
                {s.link && (
                  <Icon
                    name="chevron-right"
                    size={13}
                    className="opacity-0 transition-[opacity,transform] duration-150 group-hover:translate-x-0.5 group-hover:opacity-70"
                  />
                )}
              </div>
              <div className="mt-0.5 text-xs leading-relaxed text-muted">
                {s.detail}
              </div>
            </div>
          );
          return (
            <li
              key={i}
              className={`border-border ${!isLast ? "border-b md:border-b-0" : ""}`}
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
