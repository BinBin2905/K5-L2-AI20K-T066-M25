// Benchmark: chạy job, hiển thị tiến trình + ComparisonView.
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  useUploads,
  useModels,
  useCreateJobs,
  useCancelJob,
  useCompareGroup,
  useUploadModel,
  useSeriesList,
  useSeriesDetail,
  useCreateSeries,
  useJobResult,
} from "../hooks/useQueries";
import { useJobPolling } from "../hooks/useJobPolling";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { ProgressBar } from "../components/ui/ProgressBar";
import { Modal } from "../components/ui/Modal";
import { ComparisonView } from "../components/ComparisonView";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { getJobLogs } from "../api/jobs";
import { useToast } from "../components/ui/Toast";
import type { JobCreateRequest, JobDetailResponse } from "../api/schema";
import { ApiError } from "../api/client";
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
            {job.job_id}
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
          {job.status}
        </Badge>
      </div>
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
  const toast = useToast();
  const images = useUploads("images", null);
  const gt = useUploads("gt", null);
  const models = useModels();
  const create = useCreateJobs();
  const cancel = useCancelJob();
  const uploadModel = useUploadModel();
  const seriesList = useSeriesList(0, 100);
  const createSeries = useCreateSeries();

  const [imagesId, setImagesId] = useState("");
  const [selectedModels, setSelectedModels] = useState<string[]>([]);
  const [classes, setClasses] = useState<string[]>([]);
  const [classMapJson, setClassMapJson] = useState("");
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

  const [groupId, setGroupId] = useState<string | null>(null);
  const [jobIds, setJobIds] = useState<string[]>([]);
  const [compareNow, setCompareNow] = useState(false);

  // Model upload modal
  const [uploadOpen, setUploadOpen] = useState(false);
  const [modelFile, setModelFile] = useState<File | null>(null);
  const [modelDn, setModelDn] = useState("");

  const { jobs, allDone } = useJobPolling(jobIds);
  const groupCompare = useCompareGroup(groupId && compareNow && jobIds.length === 2 ? groupId : null);
  const singleResult = useJobResult(allDone && jobIds.length === 1 ? jobIds[0] : null);

  async function startSeries() {
    if (!imagesId || !gtId) {
      toast.push("Chọn images và GT trước khi tạo series", "error");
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
      toast.push(`Đã tạo series ${created.id}`, "ok");
    } catch (e) {
      toast.push((e as Error).message, "error");
    }
  }

  // khi 202: bắt đầu poll
  async function run() {
    if (!seriesId && !imagesId) {
      toast.push("Chọn images upload", "error");
      return;
    }
    if (selectedModels.length < 1 || selectedModels.length > 2) {
      toast.push("Chọn 1 hoặc 2 model", "error");
      return;
    }
    let classMap: Record<string, number> | undefined;
    if (classMapJson.trim()) {
      try {
        classMap = JSON.parse(classMapJson);
      } catch {
        toast.push("class_map JSON không hợp lệ", "error");
        return;
      }
    }
    try {
      const body: JobCreateRequest = seriesId
        ? {
            series_id: seriesId,
            models: selectedModels.map((model, i) => ({
              model,
              slot: selectedModels.length === 1 ? singleSlot : i === 0 ? "A" : "B",
              class_map: classMap ?? null,
            })),
          }
        : {
            models: selectedModels,
            images_upload_id: imagesId,
            gt_upload_id: gtId || null,
            classes: classes.length ? classes : null,
            class_map: classMap ?? null,
            conf_threshold: confThreshold,
            eval_conf: evalConf,
            iou_threshold: iouThreshold,
            correction_iou: correctionIou,
            device,
            skip_missing_gt: true,
            framework: "ultralytics",
          };
      const res = await create.mutateAsync(body);
      setGroupId(res.group_id);
      setCompareNow(false);
      setJobIds(res.jobs.map((j) => j.job_id));
      // Nếu tất cả reuse (200) — compare ngay
      if (res.jobs.length === 2 && res.jobs.every((j) => j.status === "done")) {
        setCompareNow(true);
      }
    } catch (e) {
      if (
        e instanceof ApiError &&
        (e.code === "upload_in_use" || e.code === "model_in_use")
      ) {
        toast.push(`${e.code} — hủy job đang giữ rồi thử lại`, "error");
      } else {
        toast.push((e as Error).message, "error");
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
          <div className="space-y-5">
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
                    <select
                      value={gtId}
                      disabled
                      className="w-full field"
                    >
                      <option value="">— không có (mAP null) —</option>
                      {gt.data?.filter((u) => u.linked_upload_id === selectedImagesId).map((u) => (
                        <option key={u.upload_id} value={u.upload_id}>
                          {u.upload_id} · {u.num_files} files
                        </option>
                      ))}
                    </select>
                    {!gtId && (
                      <div className="mt-2">
                        <Badge tone="warn" dot>
                          Không GT → mAP & correction_rate = null
                        </Badge>
                      </div>
                    )}
                  </label>
                  <div>
                    <div className="form-label">
                      <MetricLabel k="classes" />
                    </div>
                    <ClassChips classes={classes} onChange={setClasses} />
                  </div>
                  <label className="block">
                    <span className="form-label">
                      <MetricLabel k="class_map" />
                      <span className="font-normal text-muted">JSON · tuỳ chọn</span>
                    </span>
                    <textarea
                      value={classMapJson}
                      onChange={(e) => setClassMapJson(e.target.value)}
                      placeholder='{"pedestrian": 0}'
                      spellCheck={false}
                      className="h-24 w-full resize-y field font-mono text-[12px]"
                    />
                  </label>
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
                    create.isPending || (!seriesId && !imagesId) || selectedModels.length < 1
                  }
                  className="min-w-[120px]"
                >
                  {create.isPending ? (
                    <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-accent-fg/30 border-t-accent-fg" />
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

            {jobIds.length > 0 && (
              <Card
                title="Tiến trình"
                icon="terminal"
                tone="accent-3"
                className="animate-fade-up"
                right={
                  allDone ? (
                    <Badge tone="ok" dot>Hoàn tất</Badge>
                  ) : (
                    <Badge tone="accent" dot>Đang chạy</Badge>
                  )
                }
              >
                <div className="grid gap-3 md:grid-cols-2">
                  {jobs.map((j) => (
                    <JobProgress
                      key={j.job_id}
                      job={j}
                      onCancel={(id) =>
                        cancel.mutateAsync(id).catch(() => undefined)
                      }
                    />
                  ))}
                  {jobs.length === 0 && <div className="skeleton h-40" />}
                </div>
                {allDone && jobIds.length === 2 && !compareNow && (
                  <Button
                    variant="primary"
                    className="mt-4"
                    onClick={() => setCompareNow(true)}
                  >
                    <Icon name="compare" size={14} />
                    Xem so sánh
                  </Button>
                )}
                {allDone && jobIds.length === 2 && groupId && (
                  <div className="mt-5">
                    {groupCompare.error && (
                      <ErrorBanner error={groupCompare.error} />
                    )}
                    {groupCompare.data && (
                      <ComparisonView jobs={groupCompare.data.jobs} />
                    )}
                    {groupCompare.isLoading && <div className="skeleton h-40" />}
                  </div>
                )}
                {allDone && jobIds.length === 1 && (
                  <div className="mt-4">
                    {singleResult.error && <ErrorBanner error={singleResult.error} />}
                    {singleResult.data && <div className="flex flex-wrap items-stretch gap-3">
                      <div className="min-w-[160px] rounded-lg border border-border bg-surface-2/50 px-4 py-3">
                        <div className="eyebrow">mAP</div>
                        <div className="mt-1 font-mono text-[22px] tabular-nums text-fg">{singleResult.data.summary.mAP ?? "–"}</div>
                      </div>
                      <div className="min-w-[160px] rounded-lg border border-border bg-surface-2/50 px-4 py-3">
                        <div className="eyebrow">Correction rate</div>
                        <div className="mt-1 font-mono text-[22px] tabular-nums text-fg">{singleResult.data.summary.correction_rate ?? "–"}</div>
                      </div>
                      <Link to="/workspace" className="group flex items-center gap-2 rounded-lg border border-accent/30 bg-accent/[0.05] px-4 py-3 text-[13px] font-medium text-accent transition-colors hover:bg-accent/10">
                        Xem prelabel trong Workspace
                        <Icon name="chevron-right" size={14} className="transition-transform group-hover:translate-x-0.5" />
                      </Link>
                    </div>}
                  </div>
                )}
              </Card>
            )}

          <Modal
            open={uploadOpen}
            onClose={() => setUploadOpen(false)}
            title="Upload model mới"
          >
            <div className="space-y-4">
              <label className="dropzone cursor-pointer">
                <span className="flex items-center gap-2 text-[13px] font-medium text-fg-dim">
                  <Icon name="model" size={16} className="text-accent" />
                  File trọng số (.pt)
                </span>
                <input
                  type="file"
                  accept=".pt"
                  onChange={(e) => setModelFile(e.target.files?.[0] ?? null)}
                />
              </label>
              <label className="block">
                <span className="form-label">Tên hiển thị</span>
                <input
                  className="w-full field"
                  placeholder="display_name"
                  value={modelDn}
                  onChange={(e) => setModelDn(e.target.value)}
                />
              </label>
              <div className="flex items-center justify-between gap-3 border-t border-border pt-4">
                <span className="flex items-center gap-1.5 text-[11.5px] text-warn">
                  <Icon name="alert" size={13} />
                  Chỉ upload file .pt tin cậy
                </span>
                <Button
                  variant="primary"
                  disabled={!modelFile || uploadModel.isPending}
                  onClick={async () => {
                    if (!modelFile) return;
                    try {
                      const m = await uploadModel.mutateAsync({
                        file: modelFile,
                        displayName: modelDn || null,
                      });
                      toast.push(`Đã upload ${m.name}`, "ok");
                      setUploadOpen(false);
                    } catch (e) {
                      toast.push((e as Error).message, "error");
                    }
                  }}
                >
                  <Icon name="upload" size={14} />
                  Upload
                </Button>
              </div>
            </div>
          </Modal>
          </div>
        </ErrorBoundary>
      </div>
    </div>
  );
}
