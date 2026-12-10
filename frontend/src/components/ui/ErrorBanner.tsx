// Banner lỗi + URL API. Có nút mở diff, job_ids, và "Cách xử lý" từ glossary.
import { ApiError, API_URL } from "../../api/client";
import { Button } from "./Button";
import { Badge } from "./Badge";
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
    <div className="border border-danger/60 bg-[#2a0c0c] text-danger rounded p-3 text-sm space-y-2">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <div className="flex items-center gap-2">
            <Badge tone="danger">{code}</Badge>
            <span>{message}</span>
          </div>
          <div className="text-[11px] mt-1 opacity-80">API: {API_URL}</div>
          {hint && (
            <div className="text-[11px] mt-1 text-warn">Cách xử lý: {hint}</div>
          )}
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
        <div className="text-xs">Thiếu trường: {err.missing.join(", ")}</div>
      )}
      {err?.invalid && err.invalid.length > 0 && (
        <ul className="text-xs list-disc list-inside">
          {err.invalid.map((iv, i) => (
            <li key={i}>
              <span className="font-mono">{iv.field}</span> — {iv.reason}
            </li>
          ))}
        </ul>
      )}
      {diffRows.length > 0 && (
        <div className="mt-2 overflow-auto rounded border border-danger/40">
          <table className="text-xs w-full">
            <thead className="bg-black/30">
              <tr>
                <th className="text-left px-2 py-1">Trường</th>
                <th className="text-left px-2 py-1">Chi tiết</th>
              </tr>
            </thead>
            <tbody>
              {diffRows.map((r, i) => (
                <tr key={i} className="border-t border-danger/20">
                  <td className="px-2 py-1 font-mono">{r.field ?? "?"}</td>
                  <td className="px-2 py-1">
                    {r.message ?? JSON.stringify(r)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {err?.jobIds && err.jobIds.length > 0 && (
        <div className="text-xs">Job đang giữ: {err.jobIds.join(", ")}</div>
      )}
    </div>
  );
}
