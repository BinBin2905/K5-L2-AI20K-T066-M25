import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listLogFiles, listLogs, logLevels } from "../api/logs";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Icon } from "../components/ui/Icon";
import { PageHeader } from "../components/ui/PageHeader";

const pageSize = 100;

export default function LogsPage() {
  const [filters, setFilters] = useState({ file: "api.log", level: "", source: "", q: "", offset: 0, limit: pageSize });
  const [search, setSearch] = useState("");
  const files = useQuery({ queryKey: ["logFiles"], queryFn: ({ signal }) => listLogFiles(signal) });
  const file = files.data?.find((item) => item.name === filters.file)?.name ?? files.data?.[0]?.name ?? "";
  const params = { ...filters, file };
  const logs = useQuery({
    queryKey: ["logs", params],
    queryFn: ({ signal }) => listLogs(params, signal),
    enabled: Boolean(file),
  });
  const total = logs.data?.total ?? 0;
  const sources = logs.data?.sources ?? [];

  return <div className="mx-auto max-w-[1400px] space-y-5 px-4 pb-24 pt-6 sm:px-6 lg:px-8">
    <PageHeader title="Nhật ký hệ thống" icon="terminal"
      description="Tra cứu log API theo file, mức độ, nguồn phát và từ khóa." />
    <Card title="Tra cứu nhật ký" icon="terminal" tone="accent">
      <form className="space-y-3" onSubmit={(event) => {
        event.preventDefault();
        const q = search.trim();
        if (q === filters.q && filters.offset === 0) void logs.refetch();
        else setFilters((current) => ({ ...current, q, offset: 0 }));
      }}>
        <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,2fr)]">
          <label className="min-w-0">
            <span className="form-label">File log</span>
            <select className="field w-full font-mono" value={file} disabled={!files.data?.length} onChange={(event) => {
              const name = event.target.value;
              setFilters((current) => ({ ...current, file: name, source: "", offset: 0 }));
            }}>
              {!file && <option value="">Chưa có file</option>}
              {files.data?.map((item) => <option key={item.name} value={item.name}>{item.name} · {(item.size / 1024).toFixed(1)} KiB</option>)}
            </select>
          </label>
          <label className="min-w-0">
            <span className="form-label">Mức log</span>
            <select className="field w-full" value={filters.level} onChange={(event) => {
              const level = event.target.value;
              setFilters((current) => ({ ...current, level, offset: 0 }));
            }}>
              <option value="">Tất cả mức</option>
              {logLevels.map((level) => <option key={level}>{level}</option>)}
            </select>
          </label>
          <label className="min-w-0">
            <span className="form-label">Nguồn log</span>
            <select className="field w-full font-mono" value={filters.source} onChange={(event) => {
              const source = event.target.value;
              setFilters((current) => ({ ...current, source, offset: 0 }));
            }}>
              <option value="">Tất cả nguồn</option>
              {[...new Set([...sources, ...(filters.source ? [filters.source] : [])])].map((source) =>
                <option key={source} value={source}>{source}</option>)}
            </select>
          </label>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <label className="min-w-0 flex-1 basis-48">
            <span className="form-label">Từ khóa</span>
            <input type="search" className="field w-full" value={search} maxLength={200}
              placeholder="Ví dụ: upload, job ID, timeout" onChange={(event) => setSearch(event.target.value)} />
          </label>
          <Button type="submit" variant="primary" disabled={!file}>Tìm log</Button>
          <Button onClick={() => {
            void files.refetch();
            if (file) void logs.refetch();
          }}><Icon name="refresh" size={14} /> Làm mới</Button>
          <Button variant="ghost" onClick={() => {
            setSearch("");
            setFilters({ file: "api.log", level: "", source: "", q: "", offset: 0, limit: pageSize });
          }}>Xóa bộ lọc</Button>
        </div>
      </form>
    </Card>
    <Card title="Kết quả" right={<Badge tone="muted">{total.toLocaleString("vi-VN")} dòng</Badge>}>
      {files.error && <ErrorBanner error={files.error} />}
      {logs.error && <ErrorBanner error={logs.error} />}
      {(files.isPending || (file && logs.isFetching)) && <p role="status" className="mb-2 text-sm text-muted">Đang đọc log…</p>}
      {files.isSuccess && !file && <EmptyState title="Chưa có file log" />}
      {logs.isSuccess && total === 0 && <EmptyState title="Không có log khớp bộ lọc" />}
      {logs.data?.truncated && <p className="mb-3 text-xs text-warn">File vượt giới hạn đọc. Đang hiển thị kết quả trong 5 MiB cuối.</p>}
      {logs.data && total > 0 && <>
        <ol className="divide-y divide-border rounded-lg border border-border">
          {logs.data.entries.map((entry, index) => (
            <li key={filters.offset + index} className="space-y-1.5 px-3 py-2.5 hover:bg-surface-2/50">
              <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
                <time className="font-mono text-xs text-muted">{entry.time}</time>
                <Badge tone={entry.level === "ERROR" || entry.level === "CRITICAL" ? "danger" : entry.level === "WARNING" ? "warn" : "muted"}>{entry.level}</Badge>
                <span className="min-w-0 break-all font-mono text-xs text-accent">{entry.source}</span>
              </div>
              <pre className="whitespace-pre-wrap break-words font-mono text-xs leading-relaxed text-fg">{entry.message}</pre>
            </li>
          ))}
        </ol>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted">
          <Button size="sm" disabled={filters.offset === 0} onClick={() => setFilters((current) => ({ ...current, offset: Math.max(0, current.offset - pageSize) }))}>Trang trước</Button>
          <span>Trang {Math.floor(filters.offset / pageSize) + 1} / {Math.max(1, Math.ceil(total / pageSize))}</span>
          <Button size="sm" disabled={filters.offset + pageSize >= total} onClick={() => setFilters((current) => ({ ...current, offset: current.offset + pageSize }))}>Trang sau</Button>
        </div>
      </>}
    </Card>
  </div>;
}
