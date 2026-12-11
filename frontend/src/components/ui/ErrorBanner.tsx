// Banner lỗi + URL API. Có nút mở diff, job_ids, và "Cách xử lý" từ glossary.
import { ApiError, API_URL } from "../../api/client";
import { Button } from "./Button";
import { Badge } from "./Badge";
import { Icon } from "./Icon";
import { ERROR_HINTS, type ErrorKey } from "../../content/glossary";

export function ErrorBanner({
  error,
  onCancelJobs,
}: {
  error: unknown;
  onCancelJobs?: (jobIds: string[]) => void;
}) {
  if (!error) return null;
  const err = error instanceof ApiError ? error : null;
  const message = err
    ? err.message
    : ((error as Error)?.message ?? String(error));
  const code = err?.code ?? "error";
  const hint = ERROR_HINTS[code as ErrorKey];
  const diffRows = Array.isArray(err?.diff)
    ? (err?.diff as { field?: string; message?: string }[])
    : [];

  return (
    <div
      role="alert"
      className="relative overflow-hidden rounded-2xl border border-danger/25 bg-danger/[0.06] py-3.5 pl-5 pr-3.5 text-[13px] animate-fade-in"
    >
      <span className="absolute inset-y-3 left-0 w-[3px] rounded-r-full bg-danger/80" />
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 gap-2.5">
          <Icon name="alert" size={16} className="mt-0.5 text-danger" />
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="danger">{code}</Badge>
              <span className="text-fg">{message}</span>
            </div>
            <div className="font-mono text-[11px] text-muted">
              API · {API_URL}
            </div>
            {hint && (
              <div className="text-xs text-warn/90">Cách xử lý: {hint}</div>
            )}
          </div>
        </div>
        {err?.jobIds && err.jobIds.length > 0 && onCancelJobs && (
          <Button
            size="sm"
            variant="danger"
            onClick={() => onCancelJobs(err.jobIds ?? [])}
          >
            Hủy job
          </Button>
        )}
      </div>
      {err?.missing && err.missing.length > 0 && (
        <div className="mt-2 pl-[26px] text-xs text-fg-dim">
          Thiếu trường:{" "}
          <span className="font-mono">{err.missing.join(", ")}</span>
        </div>
      )}
      {err?.invalid && err.invalid.length > 0 && (
        <ul className="mt-2 list-inside list-disc pl-[26px] text-xs text-fg-dim">
          {err.invalid.map((iv, i) => (
            <li key={i}>
              <span className="font-mono text-fg">{iv.field}</span> —{" "}
              {iv.reason}
            </li>
          ))}
        </ul>
      )}
      {diffRows.length > 0 && (
        <div className="ml-[26px] mt-3 overflow-auto rounded-xl border border-danger/20">
          <table className="w-full text-xs">
            <thead className="bg-danger/[0.08] text-fg-dim">
              <tr>
                <th className="px-2.5 py-1.5 text-left font-medium">Trường</th>
                <th className="px-2.5 py-1.5 text-left font-medium">
                  Chi tiết
                </th>
              </tr>
            </thead>
            <tbody>
              {diffRows.map((r, i) => (
                <tr key={i} className="border-t border-danger/15">
                  <td className="px-2.5 py-1.5 font-mono">{r.field ?? "?"}</td>
                  <td className="px-2.5 py-1.5 text-fg-dim">
                    {r.message ?? JSON.stringify(r)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {err?.jobIds && err.jobIds.length > 0 && (
        <div className="mt-2 pl-[26px] text-xs text-fg-dim">
          Job đang giữ:{" "}
          <span className="font-mono">{err.jobIds.join(", ")}</span>
        </div>
      )}
    </div>
  );
}
