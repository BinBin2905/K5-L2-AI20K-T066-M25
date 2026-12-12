import { useQueries } from "@tanstack/react-query";
import { labels } from "../content/labels";
import { Tabs } from "../components/ui/Tabs";
import { UploadForm } from "../components/ui/UploadForm";
import { SeriesResults } from "../components/SeriesResults";
// Benchmark: chạy job, hiển thị tiến trình + ComparisonView.
import { useEffect, useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  useUploads, useUploadDetail,
  useModels,
  useCreateJobs,
  useCancelJob,
  useCompareGroup,
  useUploadModel,
  useSeriesList,
  useSeriesDetail,
  useCreateSeries,
  useJobs,
} from "../hooks/useQueries";
import { useJobPolling } from "../hooks/useJobPolling";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { ProgressBar } from "../components/ui/ProgressBar";
import { SvgStatus } from "../components/ui/SvgStatus";
import { Modal } from "../components/ui/Modal";
import { ComparisonView } from "../components/ComparisonView";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { getJobLogs } from "../api/jobs";
import { useToast } from "../components/ui/Toast";
import type { JobCreateRequest, JobDetailResponse } from "../api/schema";
import { ApiError, http } from "../api/client";
import { PageGuide } from "../components/ui/PageGuide";
import { WorkflowStepper } from "../components/ui/WorkflowStepper";
import { HintText } from "../components/ui/HintText";
import { MetricLabel } from "../components/ui/MetricLabel";
import { PageHeader } from "../components/ui/PageHeader";
import { Icon } from "../components/ui/Icon";
import { slotColor } from "../lib/colors";

function ClassChips({
  classes,
  onChange,
}: {
  classes: string[];
  onChange: (c: string[]) => void;
}) {
  const [input, setInput] = useState("");
  return (
    <div className="field flex min-h-[36px] flex-wrap items-center gap-1.5 !py-1 focus-within:border-accent/60 focus-within:shadow-glow">
      {classes.map((c) => (
        <span
          key={c}
          className="inline-flex h-6 items-center gap-1 rounded-md border border-border-strong bg-surface-3 pl-2 pr-1 font-mono text-[11.5px] text-fg animate-scale-in"
        >
          {c}
          <button
            type="button"
            onClick={() => onChange(classes.filter((x) => x !== c))}
            aria-label={`Bỏ class ${c}`}
            className="grid h-4 w-4 place-items-center rounded text-muted transition-colors hover:bg-danger/15 hover:text-danger"
          >
            <Icon name="x" size={11} strokeWidth={2.2} />
          </button>
        </span>
      ))}
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === ",") && input.trim()) {
            e.preventDefault();
            if (!classes.includes(input.trim()))
              onChange([...classes, input.trim()]);
            setInput("");
          }
        }}
        className="min-w-[120px] flex-1 bg-transparent px-1 text-[13px] outline-none placeholder:text-muted/70"
        placeholder="Nhập class rồi Enter…"
      />
    </div>
  );
}

function JobProgress({
  job,
  onCancel,
}: {
  job: JobDetailResponse;
  onCancel: (id: string) => void;
}) {
  const [logs, setLogs] = useState("");
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const t = await getJobLogs(job.job_id, 200);
        if (mounted) setLogs(t);
      } catch {
        /* noop */
      }
    };
    load();
    const id = setInterval(() => {
      if (!["queued", "running"].includes(job.status)) return;
      setNow(Date.now());
      load();
    }, 3000);
    return () => {
      mounted = false;
      clearInterval(id);
    };
  }, [job.job_id, job.status]);

  const running = job.status === "queued" || job.status === "running";

  return (
    <div className="space-y-3 rounded-lg border border-border bg-surface-2/40 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="truncate font-mono text-[13px] font-medium text-fg">
            {job.model}
          </div>
          <div className="mt-0.5 truncate font-mono text-[11px] text-muted">
            {job.slot && `Slot ${job.slot} · `}{job.job_id}
          </div>
        </div>
        <Badge
          dot
          tone={
            job.status === "done"
              ? "ok"
              : job.status === "failed"
                ? "danger"
                : "accent"
          }
        >
          {{ queued: "Đang chờ", running: "Đang chạy", done: "Hoàn tất", failed: "Thất bại", cancelled: "Đã hủy" }[job.status] ?? job.status}
        </Badge>
      </div>
      {job.started_at && <p className="text-xs text-muted">Thời gian chạy: {Math.max(0, Math.floor(((job.finished_at ? Date.parse(job.finished_at) : now) - Date.parse(job.started_at)) / 1000))} giây</p>}
      <ProgressBar
        percent={job.progress.percent ?? 0}
        label={`${job.progress.done}/${job.progress.total} ảnh`}
      />
      <dl className="grid grid-cols-3 gap-2 text-center">
        {[
          { k: "processed", v: job.counters.processed, c: "text-fg" },
          { k: "failed", v: job.counters.failed, c: job.counters.failed ? "text-danger" : "text-fg" },
          { k: "missing_gt", v: job.counters.missing_gt, c: job.counters.missing_gt ? "text-warn" : "text-fg" },
        ].map((x) => (
          <div key={x.k} className="rounded-md border border-border bg-surface/60 px-2 py-1.5">
            <dd className={`font-mono text-[14px] tabular-nums ${x.c}`}>{x.v}</dd>
            <dt className="font-mono text-[10px] text-muted">{x.k}</dt>
          </div>
        ))}
      </dl>
      {running && (
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="danger"
            onClick={() => onCancel(job.job_id)}
          >
            <Icon name="x" size={13} />
            Hủy
          </Button>
          <HintText>
            <MetricLabel k="btn_cancel" />
          </HintText>
        </div>
      )}
      {job.error && (
        <ErrorBanner
          error={
            new ApiError({
              status: 500,
              code: "job_error",
              message: job.error.message,
            })
          }
        />
      )}
      {job.warnings.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {job.warnings.map((w) => (
            <Badge key={w.code} tone="warn" title={w.message}>
              {w.code}
            </Badge>
          ))}
        </div>
      )}
      <details className="group text-xs">
        <summary className="flex cursor-pointer items-center gap-1.5 text-muted transition-colors hover:text-fg-dim">
          <Icon
            name="chevron-right"
            size={13}
            className="transition-transform duration-200 group-open:rotate-90"
          />
          <Icon name="terminal" size={13} />
          Log (200 dòng)
        </summary>
        <pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-md border border-border bg-bg p-3 font-mono text-[11px] leading-relaxed text-fg-dim">
          {logs || "…"}
        </pre>
      </details>
    </div>
  );
}

function SectionTitle({ n, children }: { n: string; children: ReactNode }) {
  return (
    <div className="mb-3 flex items-center gap-2">
      <span className="font-mono text-[10.5px] text-accent">{n}</span>
      <span className="eyebrow !text-fg-dim">{children}</span>
      <span className="h-px flex-1 bg-border" />
    </div>
  );
}

export default function BenchmarkPage() {
  const { push } = useToast();
  const images = useUploads("images", null);
  const models = useModels();
  const create = useCreateJobs();
  const cancel = useCancelJob();
  const uploadModel = useUploadModel();
  const seriesList = useSeriesList(0, 100);
  const createSeries = useCreateSeries();

  const [imagesId, setImagesId] = useState("");
  const [selectedModels, setSelectedModels] = useState<string[]>([]);
  const [classes, setClasses] = useState<string[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [confThreshold, setConfThreshold] = useState(0.25);
  const [evalConf, setEvalConf] = useState(0.001);
  const [iouThreshold, setIouThreshold] = useState(0.7);
  const [correctionIou, setCorrectionIou] = useState(0.5);
  const [device, setDevice] = useState("cuda");
  const [seriesId, setSeriesId] = useState("");
  const seriesDetail = useSeriesDetail(seriesId);
  const [seriesName, setSeriesName] = useState("");
  const [singleSlot, setSingleSlot] = useState("A");
  const linkedGtId = images.data?.find((u) => u.upload_id === imagesId)?.linked_upload_id ?? "";
  const selectedImagesId = seriesId ? seriesDetail.data?.dataset.images_upload_id ?? "" : imagesId;
  const gtId = seriesId ? seriesDetail.data?.dataset.gt_upload_id ?? "" : linkedGtId;

  const gt = useUploadDetail(gtId || null);
  const catalog = selectedModels.map(name => models.data?.models.find(m => m.name === name));
  const metadata = useQueries({ queries: selectedModels.map((name, i) => ({
    queryKey: ["model-classes", name, catalog[i]?.sha256],
    queryFn: () => http.get<Record<string, string>>(`/models/${encodeURIComponent(name)}/classes`),
    enabled: Boolean(gtId && !catalog[i]?.classes),
    staleTime: Infinity,
    retry: false,
  })) });
  const scope = seriesId
    ? (seriesDetail.data?.config as { classes?: string[] } | undefined)?.classes ?? []
    : classes;
  const rows = (gt.data?.classes ?? []).filter(name =>
    !scope.length || scope.some(item => item.toLowerCase() === name.toLowerCase()));
  const panels = selectedModels.map((model, i) => {
    const key = JSON.stringify([seriesId, gtId, gt.data?.revision, model, catalog[i]?.sha256]);
    const names = catalog[i]?.classes ?? metadata[i].data ?? {};
    const json = drafts[key] ?? "{}";
    let mapping: Record<string, number> = {};
    let error = "";
    try {
      const parsed = JSON.parse(json);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw Error();
      mapping = parsed;
      const used = new Set<number>();
      for (const [name, id] of Object.entries(mapping)) {
        if (!gt.data?.classes?.includes(name) || !Number.isInteger(id) || !(id in names) || used.has(id)) throw Error();
        used.add(id);
      }
    } catch { error = "Kiểm tra JSON, tên lớp GT và ID model. Mỗi ID chỉ được dùng một lần."; }
    const resolved = rows.map(name => {
      const matches = Object.entries(names).filter(([, label]) => label.trim().toLowerCase() === name.trim().toLowerCase());
      const id = mapping[name] ?? (matches.length === 1 ? Number(matches[0][0]) : undefined);
      return { name, id };
    });
    const ids = resolved.map(row => row.id);
    if (!error && ids.some(id => id === undefined)) error = "Chọn lớp model cho các dòng còn trống.";
    if (!error && new Set(ids).size !== ids.length) error = "Hai lớp GT đang dùng cùng một ID model.";
    return { key, model, names, mapping, resolved, json, error };
  });
  const mappingReady = !gtId || (rows.length > 0 && panels.every(panel => !panel.error));
  const [params, setParams] = useSearchParams();
  const [lastGroup, setLastGroup] = useState(() => {
    try { return localStorage.getItem("benchmark:last-group"); }
    catch { return null; }
  });
  const groupId = params.get("group") || lastGroup;
  useEffect(() => {
    if (!groupId) return;
    try { localStorage.setItem("benchmark:last-group", groupId); }
    catch { /* Storage can be unavailable. */ }
  }, [groupId]);
  const [pageTab, setPageTab] = useState(groupId ? "progress" : "configure");
  const [submitted, setSubmitted] = useState<{ group: string; ids: string[] }>();
  const groupList = useJobs({ group_id: groupId }, !!groupId);
  const jobIds = submitted?.group === groupId && submitted
    ? submitted.ids : groupList.data?.items.slice()
      .sort((a, b) => (a.slot ?? "").localeCompare(b.slot ?? "")).map((job) => job.job_id) ?? [];
  const [uploadOpen, setUploadOpen] = useState(false);
  const [modelDn, setModelDn] = useState("");
  const { jobs, allDone } = useJobPolling(jobIds);
  const compareBenchmark = jobs.find((job) => job.series_id)?.series_id;
  const groupCompare = useCompareGroup(groupId && allDone && jobs.length >= 2
    && jobs.every((job) => job.status === "done") && !compareBenchmark ? groupId : null);
  const running = jobs.findIndex((job) => job.status === "running");
  const queued = jobs.findIndex((job) => job.status === "queued");
  const currentJob = running >= 0 ? running : queued;
  const active = jobIds.length > 0 && !allDone;

  async function startSeries() {
    if (!imagesId || !gtId) {
      push("Chọn images và GT trước khi tạo series", "error");
      return;
    }
    try {
      const created = await createSeries.mutateAsync({
        name: seriesName.trim() || "Benchmark series",
        images_upload_id: imagesId,
        gt_upload_id: gtId,
        classes: classes.length ? classes : null,
        conf_threshold: confThreshold,
        eval_conf: evalConf,
        iou_threshold: iouThreshold,
        correction_iou: correctionIou,
        device,
        skip_missing_gt: true,
      });
      setSeriesId(created.id);
      push(`Đã tạo series ${created.id}`, "ok");
    } catch (e) {
      push((e as Error).message, "error");
    }
  }

  // khi 202: bắt đầu poll
  async function run() {
    if (!seriesId && !imagesId) {
      push("Chọn images upload", "error");
      return;
    }
    if (selectedModels.length < 1 || selectedModels.length > 2) {
      push("Chọn 1 hoặc 2 model", "error");
      return;
    }
    if (!mappingReady) return;
    const specs = panels.map(({model, mapping}, i) => ({
      model, slot: selectedModels.length === 1 && seriesId ? singleSlot : i === 0 ? "A" : "B",
      class_map: gtId ? mapping : null,
    }));
    try {
      const body: JobCreateRequest = seriesId
        ? {
            series_id: seriesId,
            models: specs,
          }
        : {
            models: specs,
            images_upload_id: imagesId,
            gt_upload_id: gtId || null,
            classes: classes.length ? classes : null,
            conf_threshold: confThreshold,
            eval_conf: evalConf,
            iou_threshold: iouThreshold,
            correction_iou: correctionIou,
            device,
            skip_missing_gt: true,
            framework: "ultralytics",
          };
      const res = await create.mutateAsync(body);
      const ids = res.jobs.map((job) => job.job_id);
      setLastGroup(res.group_id);
      setSubmitted({ group: res.group_id, ids });
      setParams((previous) => {
        const next = new URLSearchParams(previous);
        next.set("group", res.group_id);
        return next;
      }, { replace: true });
      setPageTab("progress");
    } catch (e) {
      if (
        e instanceof ApiError &&
        (e.code === "upload_in_use" || e.code === "model_in_use")
      ) {
        push(`${e.code} — hủy job đang giữ rồi thử lại`, "error");
      } else {
        push((e as Error).message, "error");
      }
    }
  }

  const canRun = !((!seriesId && !imagesId) || selectedModels.length < 1);

  // Nhãn slot hiển thị trên thẻ model, khớp với cách run() gán slot.
  function slotOf(name: string): string | null {
    const i = selectedModels.indexOf(name);
    if (i < 0) return null;
    if (selectedModels.length === 1) return seriesId ? singleSlot : "A";
    return i === 0 ? "A" : "B";
  }

  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        step="Bước 02 · Đánh giá"
        icon="benchmark"
        title="Benchmark"
        description="Chạy 1–2 model trên cùng một bộ dữ liệu, theo dõi tiến trình theo thời gian thực và so sánh kết quả cạnh nhau."
      />
      <div className="stagger space-y-5">
        <PageGuide pageId="benchmark" />
        <WorkflowStepper />
        <ErrorBoundary>
          <Tabs label={labels.benchmark} value={pageTab} select={setPageTab} items={[
            { id: "configure", label: labels.configure },
            { id: "progress", label: <span className="inline-flex items-center gap-2">{labels.progress}
              {active && <span role="img" aria-label={running >= 0 ? "Đang chạy" : "Đang chờ"} className="text-accent">
                <SvgStatus state={running >= 0 ? "running" : "queued"} size={14} />
              </span>}
            </span> },
          ]}>
          {pageTab === "configure" ? <div className="space-y-5">
            <Card
              title="Lượt so sánh"
              icon="compare"
              tone="accent-2"
              subtitle="Gom các lượt chạy vào một series để theo dõi delta qua từng vòng"
              right={
                seriesId ? (
                  <Badge tone="accent" dot>
                    Đang dùng series
                  </Badge>
                ) : (
                  <Badge tone="muted">Chạy lẻ</Badge>
                )
              }
            >
              <div className="grid items-end gap-3 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_auto] xl:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_auto_auto]">
                <label className="block">
                  <span className="form-label">Series</span>
                  <select value={seriesId} onChange={(e) => setSeriesId(e.target.value)} className="w-full field">
                    <option value="">Chạy riêng, không lưu lượt</option>
                    {seriesList.data?.items.map((s) => <option key={s.id} value={s.id}>{s.name} · {s.id}</option>)}
                  </select>
                </label>
                <label className="block">
                  <span className="form-label">Tên series mới</span>
                  <input value={seriesName} onChange={(e) => setSeriesName(e.target.value)} placeholder="Benchmark series" className="w-full field" />
                </label>
                <Button className="h-[34px]" onClick={startSeries} disabled={createSeries.isPending || !imagesId || !linkedGtId || Boolean(seriesId)}>
                  <Icon name="plus" size={14} />
                  Tạo series từ images + GT đã chọn
                </Button>
                {seriesId && <label className="block">
                  <span className="form-label">Slot khi chạy 1 model</span>
                  <select value={singleSlot} onChange={(e) => setSingleSlot(e.target.value)} className="w-full field">
                    <option value="A">A</option><option value="B">B</option>
                  </select>
                </label>}
              </div>
              {seriesList.error && <div className="mt-4"><ErrorBanner error={seriesList.error} /></div>}
            </Card>

            <Card
              title="Chạy benchmark"
              icon="play"
              tone="accent"
              subtitle="Chọn dữ liệu, model và ngưỡng đánh giá"
              bodyClassName="!p-0"
            >
              <div className="grid lg:grid-cols-2">
                {/* Cột trái: dữ liệu */}
                <div className="space-y-4 border-b border-border p-5 lg:border-b-0 lg:border-r">
                  <SectionTitle n="01">Dữ liệu</SectionTitle>
                  <label className="block">
                    <span className="form-label">Images upload</span>
                    <select
                      value={selectedImagesId}
                      onChange={(e) => setImagesId(e.target.value)}
                      disabled={Boolean(seriesId)}
                      className="w-full field"
                    >
                      <option value="">— chọn —</option>
                      {images.data?.map((u) => (
                        <option key={u.upload_id} value={u.upload_id}>
                          {u.upload_id} · {u.num_files} files
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block">
                    <span className="form-label">
                      GT upload
                      <span className="font-normal text-muted">(tự liên kết theo bộ ảnh)</span>
                    </span>
                    <input readOnly className="w-full field font-mono" value={
                      seriesId && seriesDetail.isLoading ? "Đang nạp dữ liệu Series…" :
                      gtId || (selectedImagesId ? "Chưa liên kết GT" : "Chọn bộ ảnh trước")
                    } />
                    {selectedImagesId && !gtId && <p className="mt-2 text-xs text-warn">
                      mAP và tỷ lệ sửa nhãn không có dữ liệu khi chạy thiếu GT. Có thể tải và liên kết GT ở Library.
                    </p>}
                  </label>
                  <div>
                    <div className="form-label">
                      <MetricLabel k="classes" />
                    </div>
                    {seriesId ? <p>{scope.join(", ") || "Tất cả lớp của series"}</p> : <ClassChips classes={classes} onChange={setClasses} />}
                  </div>
                  {gtId && <section className="space-y-3" aria-label="Đối chiếu lớp">
                    {gt.isLoading && <p>Đang đọc lớp GT…</p>}
                    {gt.isError && <button onClick={() => gt.refetch()}>Thử tải lại lớp GT</button>}
                    {gt.data && !rows.length && <p>Không có lớp GT trong phạm vi đã chọn.</p>}
                    {panels.map((panel, i) => <fieldset key={panel.key} className="space-y-2">
                      <legend className="font-semibold">Mapping · {panel.model}</legend>
                      {metadata[i].isFetching && <p>Đang đọc lớp model…</p>}
                      {metadata[i].isError && <button onClick={() => metadata[i].refetch()}>Thử tải lại lớp model</button>}
                      {panel.resolved.map(({ name, id }) => <label key={name} className="grid grid-cols-2 items-center gap-2">
                        <span>{gt.data?.classes?.indexOf(name)} · {name}</span>
                        <select aria-label={`${panel.model}: ${name}`} className="field min-w-0" value={id ?? ""}
                          onChange={e => {
                            const next = { ...panel.mapping };
                            if (e.target.value) next[name] = Number(e.target.value);
                            else delete next[name];
                            setDrafts(prev => ({ ...prev, [panel.key]: JSON.stringify(next) }));
                          }}>
                          <option value="">Chọn lớp model</option>
                          {Object.entries(panel.names).map(([k,v]) => <option key={k} value={k}>{k} · {v}</option>)}
                        </select>
                      </label>)}
                      {!seriesId && panel.resolved.some(row => row.id === undefined) && rows.length > 1 &&
                        panel.resolved.filter(row => row.id === undefined).map(({ name }) =>
                          <button type="button" key={name} className="block text-xs underline"
                            onClick={() => setClasses(rows.filter(item => item !== name))}>
                            Bỏ qua {name} cho cả benchmark
                          </button>)}
                      <details><summary>Nhập mapping bằng JSON</summary>
                        <textarea className="field w-full font-mono" aria-label={`JSON · ${panel.model}`} value={panel.json}
                          onChange={e => setDrafts({ ...drafts, [panel.key]: e.target.value })} />
                      </details>
                      {panel.error && <p role="status" className="text-xs text-warn">{panel.error}</p>}
                    </fieldset>)}
                  </section>}
                </div>

                {/* Cột phải: model + tham số */}
                <div className="space-y-5 p-5">
                  <div>
                    <SectionTitle n="02">Model</SectionTitle>
                    <div className="mb-2 flex items-center justify-between">
                      <span className="form-label !mb-0">
                        <MetricLabel k="slot" />
                        <span className="font-normal text-muted">· chọn tối đa 2</span>
                      </span>
                      <span className="font-mono text-[11px] text-muted">
                        <span className={selectedModels.length ? "text-accent" : ""}>{selectedModels.length}</span>/2
                      </span>
                    </div>
                    {models.data?.models?.length === 0 && (
                      <EmptyState icon="model" title="Chưa có model" hint="Upload bên dưới" />
                    )}
                    <div className="grid gap-2 sm:grid-cols-2">
                      {models.data?.models?.map((m) => {
                        const checked = selectedModels.includes(m.name);
                        const full = !checked && selectedModels.length >= 2;
                        const slot = slotOf(m.name);
                        return (
                          <label
                            key={m.name}
                            className={`group relative flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2.5 transition-all duration-150 ${
                              checked
                                ? "border-accent/50 bg-accent/[0.06] shadow-[0_0_0_3px_rgb(var(--accent)/0.08)]"
                                : "border-border bg-surface-2/40 hover:border-border-strong hover:bg-surface-2"
                            } ${full ? "opacity-45" : ""}`}
                          >
                            <input
                              type="checkbox"
                              className="sr-only"
                              checked={checked}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  if (selectedModels.length >= 2) return;
                                  setSelectedModels([...selectedModels, m.name]);
                                } else
                                  setSelectedModels(
                                    selectedModels.filter((x) => x !== m.name),
                                  );
                              }}
                            />
                            <span
                              className={`grid h-7 w-7 shrink-0 place-items-center rounded-md border font-mono text-[12px] font-semibold transition-colors ${
                                slot ? "border-transparent text-bg" : "border-border-strong bg-surface-3 text-muted"
                              }`}
                              style={slot ? { background: slotColor(slot === "A" ? 0 : 1) } : undefined}
                            >
                              {slot ?? <Icon name="model" size={14} />}
                            </span>
                            <span className="min-w-0 flex-1">
                              <span className="block truncate font-mono text-[12.5px] text-fg">
                                {m.display_name ?? m.name}
                              </span>
                              <span className="block text-[11px] text-muted">{m.type}</span>
                            </span>
                            <span
                              className={`grid h-4 w-4 shrink-0 place-items-center rounded border transition-colors ${
                                checked ? "border-accent bg-accent text-accent-fg" : "border-border-strong"
                              }`}
                            >
                              {checked && <Icon name="check" size={11} strokeWidth={3} />}
                            </span>
                          </label>
                        );
                      })}
                      <button
                        type="button"
                        onClick={() => setUploadOpen(true)}
                        className="flex items-center justify-center gap-2 rounded-lg border border-dashed border-border-strong px-3 py-2.5 text-xs font-medium text-muted transition-colors hover:border-accent/50 hover:bg-accent/[0.03] hover:text-accent"
                      >
                        <Icon name="upload" size={14} />
                        Upload model
                      </button>
                    </div>
                  </div>

                  <div>
                    <SectionTitle n="03">Tham số</SectionTitle>
                    <div className="grid grid-cols-2 gap-3">
                      <label className="block">
                        <span className="form-label"><MetricLabel k="conf_threshold" /></span>
                        <input
                          type="number"
                          step="0.01"
                          value={confThreshold}
                          onChange={(e) => setConfThreshold(+e.target.value)}
                          className="w-full field font-mono"
                        />
                      </label>
                      <label className="block">
                        <span className="form-label"><MetricLabel k="eval_conf" /></span>
                        <input
                          type="number"
                          step="0.001"
                          value={evalConf}
                          onChange={(e) => setEvalConf(+e.target.value)}
                          className="w-full field font-mono"
                        />
                      </label>
                      <label className="block">
                        <span className="form-label"><MetricLabel k="iou_threshold" /></span>
                        <input
                          type="number"
                          step="0.01"
                          value={iouThreshold}
                          onChange={(e) => setIouThreshold(+e.target.value)}
                          className="w-full field font-mono"
                        />
                      </label>
                      <label className="block">
                        <span className="form-label"><MetricLabel k="correction_iou" /></span>
                        <input
                          type="number"
                          step="0.01"
                          value={correctionIou}
                          onChange={(e) => setCorrectionIou(+e.target.value)}
                          className="w-full field font-mono"
                        />
                      </label>
                      <label className="col-span-2 block">
                        <span className="form-label"><MetricLabel k="device" /></span>
                        <input
                          value={device}
                          onChange={(e) => setDevice(e.target.value)}
                          className="w-full field font-mono"
                        />
                      </label>
                    </div>
                  </div>
                </div>
              </div>

              {/* Thanh hành động */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-b-xl border-t border-border bg-surface-2/40 px-5 py-3.5">
                <div className="min-w-0 text-xs">
                  {!canRun ? (
                    <HintText tone="warn">
                      Chọn bộ ảnh và ít nhất 1 model để chạy.
                    </HintText>
                  ) : (
                    <div className="flex flex-wrap items-center gap-1.5 text-muted">
                      Sẵn sàng chạy
                      {selectedModels.map((m, i) => (
                        <Badge key={m} tone="muted">
                          <span className="h-1.5 w-1.5 rounded-full" style={{ background: slotColor(i) }} />
                          {m}
                        </Badge>
                      ))}
                      <span>trên</span>
                      <span className="font-mono text-fg-dim">{selectedImagesId || seriesId}</span>
                    </div>
                  )}
                </div>
                <Button
                  variant="primary"
                  onClick={run}
                  disabled={
                    create.isPending || !mappingReady || (seriesId !== "" && !seriesDetail.data) || (!seriesId && !imagesId) || selectedModels.length < 1
                  }
                  className="min-w-[120px]"
                >
                  {create.isPending ? (
                    <SvgStatus state="running" size={14} />
                  ) : (
                    <Icon name="play" size={13} className="fill-current" />
                  )}
                  Chạy
                </Button>
              </div>
              {create.error && (
                <div className="px-5 pb-5">
                  <ErrorBanner
                    error={create.error}
                    onCancelJobs={async (ids) => {
                      for (const id of ids)
                        try {
                          await cancel.mutateAsync(id);
                        } catch {
                          /* noop */
                        }
                    }}
                  />
                </div>
              )}
            </Card>

          </div> : <Card title={labels.progress} icon="terminal" tone="accent-3">
            <div className="mb-4 flex items-center gap-3">
              {currentJob >= 0 && <p>Job {currentJob + 1}/{jobIds.length}</p>}
              {!groupId && <p>Chưa có lượt chạy. Mở tab Cấu hình và chạy để bắt đầu.</p>}
              {groupId && !jobIds.length && <p>{groupList.isFetching ? "Đang nạp lượt chạy…" : "Không tìm thấy job cho lượt này."}</p>}
            </div>
            {groupList.error && <ErrorBanner error={groupList.error} />}
            <div className="grid gap-3 lg:grid-cols-2">
              {jobs.map((job) => <JobProgress key={job.job_id} job={job}
                onCancel={(id) => cancel.mutateAsync(id).catch(() => undefined)} />)}
            </div>
            {allDone && jobs.length > 0 && <div className="mt-5">
              {compareBenchmark && groupId ? <SeriesResults key={groupId} benchmarkId={compareBenchmark} groupId={groupId} />
                : jobs.length === 1 && jobs[0].status === "done" ? <ComparisonView jobs={[]} jobId={jobs[0].job_id} />
                : groupCompare.data ? <ComparisonView jobs={groupCompare.data.jobs} /> : null}
              {groupCompare.error && <ErrorBanner error={groupCompare.error} />}
              {groupCompare.isLoading && <p>Đang nạp kết quả…</p>}
              <Link to="/workspace" className="mt-3 inline-block text-accent">Xem prelabel trong Workspace</Link>
            </div>}
          </Card>}
          </Tabs>

          <Modal
            open={uploadOpen}
            onClose={() => setUploadOpen(false)}
            title="Upload model mới"
          >
            <div className="space-y-4">
              <label className="block">
                <span className="form-label">Tên hiển thị</span>
                <input
                  className="w-full field"
                  placeholder="display_name"
                  value={modelDn}
                  onChange={(e) => setModelDn(e.target.value)}
                />
              </label>
              <UploadForm pickers={[{ label: "Model .pt", accept: ".pt", limit: 1 }]}
                send={async ([[file]], transfer) => {
                  const model = await uploadModel.mutateAsync({ file, displayName: modelDn || null, transfer });
                  return `${model.name} · 1 file`;
                }} />
              <p className="text-xs text-warn">Chỉ tải file .pt từ nguồn tin cậy.</p>
            </div>
          </Modal>
        </ErrorBoundary>
      </div>
    </div>
  );
}
