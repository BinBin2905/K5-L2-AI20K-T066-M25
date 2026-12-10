// Reports: tab Series + tab Jobs.
import { useState } from "react";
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
import { fmt } from "../lib/format";
import { useToast } from "../components/ui/Toast";
import { PageGuide } from "../components/ui/PageGuide";
import { MetricLabel } from "../components/ui/MetricLabel";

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
    <div className="space-y-3">
      <Card title="Series" right={<Badge tone="muted">{items.length}</Badge>}>
        {list.error && <ErrorBanner error={list.error} />}
        {items.length === 0 && !list.isLoading && (
          <EmptyState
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
              </TR>
            </THead>
            <tbody>
              {items.map((s) => (
                <TR key={s.id}>
                  <TD className="font-mono">{s.id}</TD>
                  <TD>{s.name ?? "–"}</TD>
                  <TD>
                    <Button size="sm" onClick={() => setId(s.id)}>
                      Xem
                    </Button>
                  </TD>
                </TR>
              ))}
            </tbody>
          </Table>
        )}
        <div className="flex gap-2 mt-2">
          <Button
            size="sm"
            onClick={() => setOffset(Math.max(0, offset - limit))}
            disabled={offset === 0}
          >
            ‹
          </Button>
          <Button size="sm" onClick={() => setOffset(offset + limit)}>
            ›
          </Button>
        </div>
      </Card>

      {id && (
        <Card title={`Series ${id}`}>
          {detail.error && <ErrorBanner error={detail.error} />}
          {detail.data && (
            <div className="space-y-2 text-xs">
              <div>{(detail.data as { name?: string }).name ?? "–"}</div>
              <div className="flex gap-2 items-end flex-wrap">
                <label>
                  <MetricLabel k="baseline" />
                  <select
                    value={baseline}
                    onChange={(e) =>
                      setBaseline(e.target.value as "first" | "previous")
                    }
                    className="ml-1 bg-surface-2 border border-border rounded px-2 py-1"
                  >
                    <option value="first">first</option>
                    <option value="previous">previous</option>
                  </select>
                </label>
                <label>
                  <MetricLabel k="rounds" />
                  <input
                    className="ml-1 bg-surface-2 border border-border rounded px-2 py-1 w-24"
                    value={rounds}
                    onChange={(e) => setRounds(e.target.value)}
                    placeholder="1,2"
                  />
                </label>
                <a
                  className="text-accent underline mb-1"
                  href={compareCsvUrl({ series_id: id, baseline, rounds })}
                  target="_blank"
                  rel="noreferrer"
                >
                  Tải CSV
                </a>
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
                  Xóa
                </Button>
              </div>
            </div>
          )}
          {compare.error && <ErrorBanner error={compare.error} />}
          {compare.data && (
            <Table>
              <THead><TR><TH>Lượt</TH><TH>Slot</TH><TH>Model</TH><TH>Trạng thái</TH><TH>mAP</TH><TH>Δ mAP ({compare.data.baseline})</TH></TR></THead>
              <tbody>
                {compare.data.rounds.flatMap((round) =>
                  Object.entries(round.slots).map(([slot, job]) => (
                    <TR key={`${round.round}-${slot}`}>
                      <TD>{round.round}</TD><TD>{slot}</TD><TD>{job.model}</TD>
                      <TD>{job.job_status}</TD><TD>{fmt(job.mAP, 4)}</TD>
                      <TD>{fmt(round.vs_baseline?.[slot]?.mAP, 4)}</TD>
                    </TR>
                  )),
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

  return (
    <div className="space-y-3">
      <Card title="Jobs (lịch sử)">
        <div className="flex flex-wrap gap-2 text-xs mb-2">
          <input
            placeholder="status"
            value={filter.status ?? ""}
            onChange={(e) =>
              setFilter({ ...filter, status: e.target.value || undefined })
            }
            className="bg-surface-2 border border-border rounded px-2 py-1 w-24"
          />
          <input
            placeholder="model"
            value={filter.model ?? ""}
            onChange={(e) =>
              setFilter({ ...filter, model: e.target.value || undefined })
            }
            className="bg-surface-2 border border-border rounded px-2 py-1 w-32"
          />
          <input
            placeholder="series_id"
            value={filter.series_id ?? ""}
            onChange={(e) =>
              setFilter({ ...filter, series_id: e.target.value || undefined })
            }
            className="bg-surface-2 border border-border rounded px-2 py-1 w-32"
          />
        </div>
        {jobs.error && <ErrorBanner error={jobs.error} />}
        {jobs.data?.items.length === 0 && <EmptyState title="Không có job" />}
        {jobs.data && jobs.data.items.length > 0 && (
          <Table>
            <THead>
              <TR>
                <TH>id</TH>
                <TH>model</TH>
                <TH>status</TH>
                <TH>mAP</TH>
                <TH>latency</TH>
              </TR>
            </THead>
            <tbody>
              {jobs.data.items.map((j) => (
                <TR key={j.job_id}>
                  <TD>
                    <input
                      type="checkbox"
                      checked={selected.includes(j.job_id)}
                      onChange={(e) => {
                        if (e.target.checked)
                          setSelected([...selected, j.job_id]);
                        else
                          setSelected(selected.filter((x) => x !== j.job_id));
                      }}
                    />
                  </TD>
                  <TD className="font-mono">{j.job_id}</TD>
                  <TD className="font-mono">{j.model}</TD>
                  <TD>
                    <Badge
                      tone={
                        j.status === "done"
                          ? "ok"
                          : j.status === "failed"
                            ? "danger"
                            : "accent"
                      }
                    >
                      {j.status}
                    </Badge>
                  </TD>
                  <TD>{fmt(j.metrics_brief?.mAP)}</TD>
                  <TD>{fmt(j.metrics_brief?.latency_ms, 2)}</TD>
                  <TD>
                    <Button
                      size="sm"
                      variant="ghost"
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
                      note
                    </Button>
                    <Button
                      size="sm"
                      variant="danger"
                      onClick={async () => {
                        if (confirm("Xóa job?"))
                          try {
                            await del.mutateAsync(j.job_id);
                          } catch (e) {
                            toast.push((e as Error).message, "error");
                          }
                      }}
                    >
                      xóa
                    </Button>
                  </TD>
                </TR>
              ))}
            </tbody>
          </Table>
        )}
        <div className="flex gap-2 mt-2">
          <Button
            size="sm"
            onClick={() => setOffset(Math.max(0, offset - limit))}
            disabled={offset === 0}
          >
            ‹
          </Button>
          <Button size="sm" onClick={() => setOffset(offset + limit)}>
            ›
          </Button>
          <span className="text-xs text-muted self-center">
            {selected.length} job chọn
          </span>
        </div>
      </Card>

      {selected.length >= 2 && (
        <Card title={`So sánh ${selected.length} job`}>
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
  return (
    <div className="p-4 space-y-4">
      <h1 className="text-xl font-semibold">Reports</h1>
      <PageGuide pageId="reports" />
      <div className="flex gap-1">
        <Button
          size="sm"
          variant={tab === "series" ? "primary" : "secondary"}
          onClick={() => setTab("series")}
        >
          Series
        </Button>
        <Button
          size="sm"
          variant={tab === "jobs" ? "primary" : "secondary"}
          onClick={() => setTab("jobs")}
        >
          Jobs
        </Button>
      </div>
      <ErrorBoundary>
        {tab === "series" ? <SeriesTab /> : <JobsTab />}
      </ErrorBoundary>
    </div>
  );
}
