// 5 bước ở đầu trang Benchmark, tô bước hiện tại theo trạng thái thật.
import { Link } from "react-router-dom";
import { useModels, useUploads, useJobs } from "../../hooks/useQueries";
import { WORKFLOW_STEPS } from "../../content/glossary";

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

  return (
    <div className="bg-surface border border-border rounded p-3">
      <div className="grid gap-2 md:grid-cols-5">
        {WORKFLOW_STEPS.map((s, i) => {
          const isCurrent = i === current;
          const isDone = i < current || (i === 2 && hasDoneJob);
          const cls = isCurrent
            ? "border-accent bg-[#0b203a] text-accent"
            : isDone
              ? "border-ok bg-[#0b2a1a] text-ok"
              : "border-border bg-surface-2 text-fg";
          const inner = (
            <div className={`rounded border p-2 text-xs h-full ${cls}`}>
              <div className="font-semibold flex items-center gap-1">
                <span className="opacity-70">{i + 1}.</span>
                {s.label}
              </div>
              <div className="text-[11px] mt-1 leading-snug">{s.detail}</div>
              {s.example && (
                <div className="text-[10px] text-muted mt-1">
                  Ví dụ: {s.example}
                </div>
              )}
            </div>
          );
          return s.link ? (
            <Link key={i} to={s.link} className="block h-full">
              {inner}
            </Link>
          ) : (
            <div key={i} className="h-full">
              {inner}
            </div>
          );
        })}
      </div>
    </div>
  );
}
