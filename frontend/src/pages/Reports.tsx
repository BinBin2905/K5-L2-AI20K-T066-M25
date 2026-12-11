import { SeriesResults } from "../components/SeriesResults";
import { labels } from "../content/labels";
// Reports: tab Series + tab Jobs.
import { useState, type ReactNode } from "react";
import {
  useCompareJobIds,
  useCompareSeries,
  useDeleteJob,
  useDeleteSeries,
  useJobs,
  usePatchJob,
  usePatchSeries,
  useSeriesDetail,
  useSeriesList,
} from "../hooks/useQueries";
import { compareCsvUrl } from "../api/compare";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Table, THead, TH, TR, TD } from "../components/ui/Table";
import { ComparisonView } from "../components/ComparisonView";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { fmt, fmtDelta } from "../lib/format";
import { deltaClassFor } from "../lib/delta";
import { useToast } from "../components/ui/Toast";
import { PageGuide } from "../components/ui/PageGuide";
import { MetricLabel } from "../components/ui/MetricLabel";
import { PageHeader } from "../components/ui/PageHeader";
import { Icon } from "../components/ui/Icon";

function statusTone(s: string): "ok" | "danger" | "accent" | "warn" | "muted" {
  if (s === "done") return "ok";
  if (s === "failed") return "danger";
  if (s === "cancelled") return "warn";
  if (s === "queued" || s === "running") return "accent";
  return "muted";
}

function Pager({
  offset,
  limit,
  onChange,
  children,
}: {
  offset: number;
  limit: number;
  onChange: (o: number) => void;
  children?: ReactNode;
}) {
  return (
    <div className="mt-3 flex items-center gap-2">
      <Button
        size="sm"
        onClick={() => onChange(Math.max(0, offset - limit))}
        disabled={offset === 0}
        aria-label="Trang trước"
      >
        <Icon name="chevron-left" size={14} />
      </Button>
      <span className="font-mono text-[11px] text-muted">
        trang <span className="text-fg-dim">{Math.floor(offset / limit) + 1}</span>
      </span>
      <Button
        size="sm"
        onClick={() => onChange(offset + limit)}
        aria-label="Trang sau"
      >
        <Icon name="chevron-right" size={14} />
      </Button>
      {children}
    </div>
  );
}

function SeriesTab() {
  const toast = useToast();
  const [offset, setOffset] = useState(0);
  const limit = 20;
  const list = useSeriesList(offset, limit);
  const [id, setId] = useState<string | null>(null);
  const detail = useSeriesDetail(id);
  const [baseline, setBaseline] = useState<"first" | "previous">("first");
  const [rounds, setRounds] = useState("");
  const compare = useCompareSeries(id, baseline, rounds);
  const patch = usePatchSeries();
  const del = useDeleteSeries();

  const items =
    (list.data as { items?: { id: string; name?: string }[] })?.items ??
    [];

  return (
    <div className="space-y-5">
      <Card
        title={labels.benchmark}
        icon="layers"
        tone="accent-2"
        subtitle="Mỗi Benchmark gom các Series trên cùng bộ dữ liệu"
        right={<Badge tone="muted">{items.length} {labels.benchmark}</Badge>}
      >
        {list.error && <div className="mb-4"><ErrorBanner error={list.error} /></div>}
        {list.isLoading && <div className="skeleton h-24" />}
        {items.length === 0 && !list.isLoading && (
          <EmptyState
            icon="layers"
            title="Chưa có series"
            hint="Bước tiếp theo: tạo series qua API hoặc xem hướng dẫn. Ví dụ: series bdd-round-1."
          />
        )}
        {items.length > 0 && (
          <Table>
            <THead>
              <TR>
                <TH>id</TH>
                <TH>name</TH>
                <TH className="w-px" />
              </TR>
            </THead>
            <tbody>
              {items.map((s) => (
                <TR
                  key={s.id}
                  className={id === s.id ? "!bg-accent/[0.05]" : ""}
                >
                  <TD className="font-mono !text-fg">
                    <span className="flex items-center gap-2">
                      {id === s.id && (
                        <span className="h-1.5 w-1.5 rounded-full bg-accent" />
                      )}
                      {s.id}
                    </span>
                  </TD>
                  <TD>{s.name ?? "–"}</TD>
                  <TD>
                    <Button
                      size="sm"
                      variant={id === s.id ? "primary" : "secondary"}
                      onClick={() => setId(s.id)}
                    >
                      Xem
                      <Icon name="chevron-right" size={13} />
                    </Button>
                  </TD>
                </TR>
              ))}
            </tbody>
          </Table>
        )}
        <Pager offset={offset} limit={limit} onChange={setOffset} />
      </Card>

      {id && (
        <Card
          key={id}
          title={
            <span className="flex items-center gap-2">
              {labels.benchmark}
              <span className="font-mono text-[12px] font-normal text-muted">
                {id}
              </span>
            </span>
          }
          icon="reports"
          className="animate-fade-up"
          tone="accent"
          right={
            detail.data ? (
              <div className="flex items-center gap-1">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={async () => {
                    const name = prompt(
                      "Tên mới",
                      (detail.data as { name?: string }).name ?? "",
                    );
                    if (name !== null) {
                      try {
                        await patch.mutateAsync({ id, body: { name } });
                        toast.push("Đã cập nhật", "ok");
                      } catch (e) {
                        toast.push((e as Error).message, "error");
                      }
                    }
                  }}
                >
                  <Icon name="edit" size={13} />
                  Sửa tên
                </Button>
                <Button
                  size="sm"
                  variant="danger"
                  onClick={async () => {
                    if (confirm("Xóa series? (jobs vẫn còn)")) {
                      try {
                        await del.mutateAsync({ id, deleteJobs: false });
                        setId(null);
                        toast.push("Đã xóa", "ok");
                      } catch (e) {
                        toast.push((e as Error).message, "error");
                      }
                    }
                  }}
                >
                  <Icon name="trash" size={13} />
                  Xóa
                </Button>
              </div>
            ) : null
          }
        >
          {detail.error && <ErrorBanner error={detail.error} />}
          {detail.isLoading && <div className="skeleton h-16" />}
          {detail.data && (
            <div className="mb-4 space-y-4">
              <div className="text-[15px] font-semibold text-fg">
                {(detail.data as { name?: string }).name ?? "–"}
              </div>
              <div className="flex flex-wrap items-end gap-3 rounded-lg border border-border bg-surface-2/30 p-3">
                <label className="block">
                  <span className="form-label">
                    <MetricLabel k="baseline" />
                  </span>
                  <select
                    value={baseline}
                    onChange={(e) =>
                      setBaseline(e.target.value as "first" | "previous")
                    }
                    className="field min-w-[140px]"
                  >
                    <option value="first">first</option>
                    <option value="previous">previous</option>
                  </select>
                </label>
                <label className="block">
                  <span className="form-label">
                    <MetricLabel k="rounds" />
                  </span>
                  <input
                    className="field w-28 font-mono"
                    value={rounds}
                    onChange={(e) => setRounds(e.target.value)}
                    placeholder="1,2"
                  />
                </label>
                <a
                  className="inline-flex h-[34px] items-center gap-1.5 rounded-md border border-border-strong bg-surface-3 px-3 text-xs font-medium text-fg transition-colors hover:border-accent/50 hover:text-accent"
                  href={compareCsvUrl({ series_id: id, baseline, rounds })}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Icon name="download" size={14} />
                  Tải CSV
                </a>
              </div>
            </div>
          )}
          {id && <SeriesResults key={id} benchmarkId={id} />}
          {compare.error && <ErrorBanner error={compare.error} />}
          {compare.isLoading && <div className="skeleton h-32" />}
          {compare.data && (
            <Table>
              <THead><TR><TH>Lượt</TH><TH>Slot</TH><TH>Model</TH><TH>Trạng thái</TH><TH className="text-right">mAP</TH><TH className="text-right">Δ mAP ({compare.data.baseline})</TH></TR></THead>
              <tbody>
                {compare.data.rounds.flatMap((round) =>
                  Object.entries(round.slots).map(([slot, job]) => {
                    const d = round.vs_baseline?.[slot]?.mAP;
                    return (
                      <TR key={`${round.round}-${slot}`}>
                        <TD className="font-mono">#{round.round}</TD>
                        <TD><Badge tone="muted">{slot}</Badge></TD>
                        <TD className="font-mono !text-fg">{typeof job.model === "string" ? job.model : job.model.name}</TD>
                        <TD><Badge tone={statusTone(job.job_status)} dot>{job.job_status}</Badge></TD>
                        <TD className="text-right font-mono !text-fg">{fmt(job.mAP, 4)}</TD>
                        <TD className={`text-right font-mono ${deltaClassFor("mAP", d)}`}>
                          {fmtDelta(d)}
                        </TD>
                      </TR>
                    );
                  }),
                )}
              </tbody>
            </Table>
          )}
        </Card>
      )}
    </div>
  );
}

function JobsTab() {
  const toast = useToast();
  const [filter, setFilter] = useState<{
    status?: string;
    model?: string;
    series_id?: string;
  }>({});
  const [offset, setOffset] = useState(0);
  const limit = 20;
  const jobs = useJobs({ ...filter, offset, limit });
  const patch = usePatchJob();
  const del = useDeleteJob();
  const [selected, setSelected] = useState<string[]>([]);
  const compare = useCompareJobIds(selected);

  const filters: { key: "status" | "model" | "series_id"; w: string }[] = [
    { key: "status", w: "w-32" },
    { key: "model", w: "w-40" },
    { key: "series_id", w: "w-40" },
  ];

  return (
    <div className="space-y-5">
      <Card
        title="Jobs (lịch sử)"
        icon="terminal"
        tone="accent-3"
        subtitle="Tick từ 2 job trở lên để so sánh"
        right={
          selected.length > 0 ? (
            <span className="flex items-center gap-1.5">
              <Badge tone="accent" dot>
                {selected.length} job chọn
              </Badge>
              <Button
                size="sm"
                variant="ghost"
                className="!h-6 !px-2"
                onClick={() => setSelected([])}
              >
                Bỏ chọn
              </Button>
            </span>
          ) : null
        }
      >
        <div className="mb-4 flex flex-wrap gap-2">
          {filters.map((f) => (
            <div key={f.key} className="relative">
              <Icon
                name="search"
                size={13}
                className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-muted"
              />
              <input
                placeholder={f.key}
                value={filter[f.key] ?? ""}
                onChange={(e) =>
                  setFilter({ ...filter, [f.key]: e.target.value || undefined })
                }
                className={`field !pl-8 font-mono text-xs ${f.w}`}
              />
            </div>
          ))}
          {(filter.status || filter.model || filter.series_id) && (
            <Button size="sm" variant="ghost" className="h-[34px]" onClick={() => setFilter({})}>
              <Icon name="x" size={13} />
              Xoá lọc
            </Button>
          )}
        </div>
        {jobs.error && <div className="mb-4"><ErrorBanner error={jobs.error} /></div>}
        {jobs.isLoading && <div className="skeleton h-32" />}
        {jobs.data?.items.length === 0 && <EmptyState icon="terminal" title="Không có job" />}
        {jobs.data && jobs.data.items.length > 0 && (
          <Table>
            <THead>
              <TR>
                <TH className="w-px" />
                <TH>id</TH>
                <TH>model</TH>
                <TH>status</TH>
                <TH className="text-right">mAP</TH>
                <TH className="text-right">latency</TH>
                <TH className="w-px" />
              </TR>
            </THead>
            <tbody>
              {jobs.data.items.map((j) => {
                const isSel = selected.includes(j.job_id);
                return (
                  <TR key={j.job_id} className={isSel ? "!bg-accent/[0.05]" : ""}>
                    <TD>
                      <input
                        type="checkbox"
                        aria-label={`Chọn job ${j.job_id}`}
                        checked={isSel}
                        onChange={(e) => {
                          if (e.target.checked)
                            setSelected([...selected, j.job_id]);
                          else
                            setSelected(selected.filter((x) => x !== j.job_id));
                        }}
                      />
                    </TD>
                    <TD className="font-mono">{j.job_id}</TD>
                    <TD className="font-mono !text-fg">{j.model}</TD>
                    <TD>
                      <Badge tone={statusTone(j.status)} dot>
                        {j.status}
                      </Badge>
                    </TD>
                    <TD className="text-right font-mono !text-fg">{fmt(j.metrics_brief?.mAP)}</TD>
                    <TD className="text-right font-mono">
                      {fmt(j.metrics_brief?.latency_ms, 2)}
                      <span className="ml-0.5 text-muted">ms</span>
                    </TD>
                    <TD>
                      <div className="flex justify-end gap-0.5">
                        <Button
                          size="sm"
                          variant="ghost"
                          className="!px-2"
                          title="Sửa ghi chú"
                          aria-label={`Sửa ghi chú job ${j.job_id}`}
                          onClick={async () => {
                            const note = prompt("Note mới", "");
                            if (note !== null) {
                              try {
                                await patch.mutateAsync({
                                  id: j.job_id,
                                  body: { note },
                                });
                                toast.push("Đã cập nhật", "ok");
                              } catch (e) {
                                toast.push((e as Error).message, "error");
                              }
                            }
                          }}
                        >
                          <Icon name="edit" size={14} />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          className="!px-2 text-muted hover:!bg-danger/10 hover:!text-danger"
                          title="Xóa job"
                          aria-label={`Xóa job ${j.job_id}`}
                          onClick={async () => {
                            if (confirm("Xóa job?"))
                              try {
                                await del.mutateAsync(j.job_id);
                              } catch (e) {
                                toast.push((e as Error).message, "error");
                              }
                          }}
                        >
                          <Icon name="trash" size={14} />
                        </Button>
                      </div>
                    </TD>
                  </TR>
                );
              })}
            </tbody>
          </Table>
        )}
        <Pager offset={offset} limit={limit} onChange={setOffset}>
          <span className="ml-auto font-mono text-[11px] text-muted">
            {selected.length} job chọn
          </span>
        </Pager>
      </Card>

      {selected.length >= 2 && (
        <Card
          title={`So sánh ${selected.length} job`}
          icon="compare"
          className="animate-fade-up"
          tone="accent-2"
        >
          {compare.error && <ErrorBanner error={compare.error} />}
          {compare.data && <ComparisonView jobs={compare.data.jobs} />}
          {compare.isLoading && <div className="skeleton h-40" />}
        </Card>
      )}
    </div>
  );
}

export default function ReportsPage() {
  const [tab, setTab] = useState<"series" | "jobs">("series");
  const tabs = [
    { id: "series" as const, label: labels.benchmark, icon: "layers" as const },
    { id: "jobs" as const, label: "Jobs", icon: "terminal" as const },
  ];
  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        step="Bước 04 · Báo cáo"
        icon="reports"
        title="Reports"
        description="Theo dõi các series qua từng lượt, xem lịch sử job, so sánh và xuất CSV để báo cáo."
        right={
          <div
            role="tablist"
            aria-label="Chọn loại báo cáo"
            className="relative inline-flex rounded-lg border border-border bg-surface p-1 shadow-card"
          >
            {/* nền trượt dưới tab đang chọn */}
            <span
              className="absolute bottom-1 top-1 w-[calc(50%-4px)] rounded-md bg-surface-3 shadow-[inset_0_0_0_1px_rgb(var(--border-strong)),0_1px_2px_rgb(0_0_0/0.4)] transition-transform duration-300 ease-out-expo"
              style={{ transform: tab === "jobs" ? "translateX(100%)" : "none" }}
            />
            {tabs.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={tab === t.id}
                onClick={() => setTab(t.id)}
                className={`relative z-[1] inline-flex h-8 w-28 items-center justify-center gap-1.5 rounded-md text-[13px] font-medium transition-colors ${
                  tab === t.id ? "text-fg" : "text-muted hover:text-fg-dim"
                }`}
              >
                <Icon
                  name={t.icon}
                  size={14}
                  className={tab === t.id ? "text-accent" : ""}
                />
                {t.label}
              </button>
            ))}
          </div>
        }
      />
      <div className="stagger space-y-5">
        <PageGuide pageId="reports" />
        <ErrorBoundary>
          <div key={tab} className="animate-fade-up">
            {tab === "series" ? <SeriesTab /> : <JobsTab />}
          </div>
        </ErrorBoundary>
      </div>
    </div>
  );
}
