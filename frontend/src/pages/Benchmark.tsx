import { uploadFileUrl } from "../api/uploads";
import { useQueries, useQuery } from "@tanstack/react-query";
import { labels } from "../content/labels";
import { Tabs } from "../components/ui/Tabs";
import { UploadForm } from "../components/ui/UploadForm";
import { SeriesResults } from "../components/SeriesResults";
// Benchmark: chạy job, hiển thị tiến trình + ComparisonView.
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  useUploads, useUploadDetail, useUploadFiles,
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
        className="w-full flex-1 bg-transparent px-1 text-[13px] outline-none placeholder:text-muted/70"
        placeholder="Để trống để chọn tất cả"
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

  const steps = ["Chờ", "Chuẩn bị", "Dự đoán", "Tổng hợp", "Hoàn tất"];
  const stopped = job.status === "failed" || job.status === "cancelled";
  const stage = job.status === "done" ? 4 : job.status === "queued" ? 0
    : job.progress.stage ? { prepare: 1, predict: 2, report: 3 }[job.progress.stage]
    : job.progress.done ? 2 : job.started_at ? 1 : 0;
  const running = job.status === "queued" || job.status === "running";

  return (
    <div className="min-w-0 space-y-3 rounded-lg border border-border bg-surface-2/40 p-3 sm:p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="break-all font-mono text-[13px] font-medium text-fg">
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
      {typeof job.model_meta?.runtime_state === "string" && <p className="text-xs text-fg-dim" role="status">
        Runtime mô phỏng · {({provisioning:"Đang cấp", running:"Đang chạy", releasing:"Đang thu hồi", released:"Đã thu hồi", cleanup_failed:"Thu hồi thất bại"} as Record<string,string>)[job.model_meta.runtime_state]}
      </p>}
      {job.started_at && <p className="text-xs text-muted">Thời gian chạy: {Math.max(0, Math.floor(((job.finished_at ? Date.parse(job.finished_at) : now) - Date.parse(job.started_at)) / 1000))} giây</p>}
      <div className="rounded-lg border border-border bg-surface p-3">
        <div className="mb-3 flex justify-between text-xs font-medium">
          <span>Quy trình</span>
          <span aria-live="polite">{stopped ? "Dừng tại " : ""}{steps[stage]}</span>
        </div>
        <ol className="grid grid-cols-5 text-center text-[11px] leading-tight">
          {steps.map((label, i) => {
            const done = i < stage || stage === 4;
            const tone = done ? "text-ok" : i !== stage ? "text-muted" : stopped ? "text-danger" : "text-accent";
            return <li key={label} className={`relative ${tone}`} aria-current={i === stage ? "step" : undefined}>
              {i > 0 && <span className={`absolute top-3 right-1/2 w-full border-t ${i <= stage ? "border-ok" : "border-border"}`} />}
              <span className="relative z-10 mx-auto mb-1 grid size-6 place-items-center rounded-full border border-current bg-surface font-mono">
                {done ? <Icon name="check" size={14} /> : i + 1}
              </span>{label}
            </li>;
          })}
        </ol>
        {stage === 3 && running && <p className="mt-3 text-xs text-muted">Đã xử lý ảnh. Đang tổng hợp chỉ số và ghi báo cáo.</p>}
      </div>
      <ProgressBar
        percent={job.progress.percent ?? 0}
        label={`${job.progress.done}/${job.progress.total} ảnh`}
      />
      <dl className="grid grid-cols-3 gap-2 text-center">
        {[
          { k: "Đã xử lý", v: job.counters.processed, c: "text-fg" },
          { k: "Lỗi", v: job.counters.failed, c: job.counters.failed ? "text-danger" : "text-fg" },
          { k: "Thiếu GT", v: job.counters.missing_gt, c: job.counters.missing_gt ? "text-warn" : "text-fg" },
        ].map((x) => (
          <div key={x.k} className="rounded-md border border-border bg-surface/60 px-2 py-1.5">
            <dd className={`font-mono text-[14px] tabular-nums ${x.c}`}>{x.v}</dd>
            <dt className="text-[11px] text-muted">{x.k}</dt>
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
          <HintText>Dừng sau ảnh đang xử lý.</HintText>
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
              {w.code === "cuda_unavailable_fallback_cpu" ? "Đã chuyển sang CPU" : w.code}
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

function DatasetCover({ id }: { id: string }) {
  const files = useUploadFiles(id, 0, 1);
  const file = files.data?.items?.[0];
  const [failed, setFailed] = useState(false);
  return <span className="grid h-24 place-items-center overflow-hidden bg-surface-2 text-muted">
    {file && !failed ? <img loading="lazy" className="h-24 w-full object-cover" src={uploadFileUrl(id, file.name)} alt="" onError={() => setFailed(true)} />
      : <Icon name="image" size={22}/>}
  </span>;
}

export default function BenchmarkPage() {
  const { push } = useToast();
  const images = useUploads("images", null);
  const models = useModels();
  const cancel = useCancelJob();
  const uploadModel = useUploadModel();
  const seriesList = useSeriesList(0, 100);
  const createSeries = useCreateSeries();

  const [imagesId, setImagesId] = useState("");
  const [selectedModels, setSelectedModels] = useState<string[]>([]);
  const [imageKey, setImageKey] = useState("");
  const managed = selectedModels.some(name => /^managed-[a-f0-9]{16}\.api$/.test(name));
  const create = useCreateJobs(managed ? imageKey : undefined);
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
  type Framework = NonNullable<JobCreateRequest["framework"]>;
  const [runners, setRunners] = useState<Record<string, Framework>>({});
  const profiles = useQuery({
    queryKey: ["runners", "guide"],
    queryFn: () => http.get<{id: Framework; suffix: string; label: string; hint: string; benefit: string; limitation: string}[]>("/runners"),
  });
  const options = (name: string) => profiles.data?.filter(p => name.endsWith(p.suffix)) ?? [];
  const runnerFor = (name: string) => runners[name] ?? options(name)[0]?.id;
  const catalog = selectedModels.map(name => models.data?.models?.find(m => m.name === name));
  const scope = seriesId
    ? (seriesDetail.data?.config as { classes?: string[] } | undefined)?.classes ?? []
    : classes;
  const metadata = useQueries({ queries: selectedModels.map((name, i) => ({
    queryKey: ["mapping", name, runnerFor(name), catalog[i]?.sha256, gtId, gt.data?.revision, scope],
    queryFn: () => http.post<{
      names: Record<string, string>;
      rows: { name: string; id: number | null }[];
      revision: number;
    }>(`/models/${encodeURIComponent(name)}/mapping?framework=${runnerFor(name)}&gt_id=${gtId}`, scope),
    enabled: Boolean(gt.data && gtId && runnerFor(name)),
    staleTime: Infinity,
    retry: false,
  })) });
  const rows = metadata[0]?.data?.rows.map(r => r.name) ?? [];
  const panels = selectedModels.map((model, i) => {
    const key = JSON.stringify([gtId, gt.data?.revision, model, runnerFor(model), catalog[i]?.sha256]);
    const names = metadata[i].data?.names ?? {};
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
    const resolved = (metadata[i].data?.rows ?? []).map(({ name, id }) =>
      ({ name, id: Object.hasOwn(mapping, name) ? mapping[name] : id ?? undefined }));
    if (metadata[i].data && metadata[i].data.revision !== gt.data?.revision)
      error = "GT đã thay đổi. Tải lại dataset trước khi chạy.";
    const manual = resolved.filter(row => Object.hasOwn(mapping, row.name)).length;
    const ids = resolved.map(row => row.id);
    if (!error && ids.some(id => id === undefined)) error = "Chọn lớp model cho các dòng còn trống.";
    if (!error && new Set(ids).size !== ids.length) error = "Hai lớp GT đang dùng cùng một ID model.";
    return { key, model, names, mapping, resolved, json, error, manual, missing: ids.filter(id => id === undefined).length };
  });
  const thresholdsValid = 0 <= evalConf && evalConf <= confThreshold && confThreshold <= 1;
  const mappingReady = selectedModels.every(runnerFor) && (seriesId || thresholdsValid)
    && (!gtId || (gt.isSuccess && panels.every((panel, i) => metadata[i].isSuccess && !metadata[i].isFetching && panel.resolved.length > 0 && !panel.error)));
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
  const [pageTab, setPageTab] = useState(groupId && !params.has("new") ? "progress" : "configure");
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
    const external = selectedModels.filter(name => runnerFor(name) === "external");
    const destinations = external.map(name => catalog.find(m => m?.name === name)?.display_name || name);
    if (external.length && !window.confirm(`Gửi toàn bộ ảnh của bộ ${selectedImagesId} đến ${destinations.join(", ")} để dự đoán? Chỉ tiếp tục nếu bạn được phép chia sẻ ảnh.`)) return;
    const specs = panels.map(({model, resolved}, i) => ({
      allow_external: external.includes(model),
      expected_sha256: catalog[i]?.sha256,
      model, framework: runnerFor(model), slot: selectedModels.length === 1 && seriesId ? singleSlot : i === 0 ? "A" : "B",
      class_map: gtId ? Object.fromEntries(resolved.map(({name, id}) => [name, id!])) : null,
    }));
    try {
      const body: JobCreateRequest = seriesId
        ? {
            series_id: seriesId,
            models: specs,
          }
        : {
            models: specs,
            images_revision: images.data?.find(u => u.upload_id === imagesId)?.revision,
            gt_revision: gt.data?.revision,
            images_upload_id: imagesId,
            gt_upload_id: gtId || null,
            classes: classes.length ? classes : null,
            conf_threshold: confThreshold,
            eval_conf: evalConf,
            iou_threshold: iouThreshold,
            correction_iou: correctionIou,
            device,
            skip_missing_gt: true,
            framework: runnerFor(selectedModels[0]),
          };
      const res = await create.mutateAsync(body);
      setImageKey("");
      const ids = res.jobs.map((job) => job.job_id);
      setLastGroup(res.group_id);
      setSubmitted({ group: res.group_id, ids });
      setParams((previous) => {
        const next = new URLSearchParams(previous);
        next.delete("new");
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
    <div className="page">
      <PageHeader
        title="Benchmark"
        right={<Link className="action" to="/reports?tab=jobs">Lịch sử chạy ↗</Link>}
      />
      <div className="space-y-5">
        <ErrorBoundary>
          <Tabs label={labels.benchmark} value={pageTab} select={setPageTab} items={[
            { id: "configure", label: labels.configure },
            { id: "progress", label: <span className="inline-flex items-center gap-2">{labels.progress}
              {active && <span role="img" aria-label={running >= 0 ? "Đang chạy" : "Đang chờ"} className="text-accent">
                <SvgStatus state={running >= 0 ? "running" : "queued"} size={14} />
              </span>}
            </span> },
          ]}>
          {pageTab === "configure" ? (
            <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1.6fr)_minmax(330px,1fr)]">
              <div className="min-w-0 space-y-6">
                <section className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="section-title">Bộ ảnh</h2>
                    <Link className="action" to="/library">+ Tải ảnh lên</Link>
                  </div>
                  {images.error && <ErrorBanner error={images.error}/>}
                  {images.isLoading && <div className="skeleton h-40"/>}
                  {images.data?.length === 0 && <Link to="/library" className="dropzone items-center">Chọn ảnh hoặc tệp ZIP từ máy</Link>}
                  <div className="grid grid-cols-2 gap-3">
                    {images.data?.slice(0, 4).map(u => (
                      <button key={u.upload_id} type="button" disabled={Boolean(seriesId)}
                        className="dataset" aria-pressed={selectedImagesId === u.upload_id}
                        onClick={() => { setImagesId(selectedImagesId === u.upload_id ? "" : u.upload_id); setClasses([]); }}>
                        <DatasetCover id={u.upload_id}/>
                        <span className="flex items-center justify-between gap-2 px-3 pt-3">
                          <strong className="truncate">{u.name || u.upload_id}</strong>
                          <span className="selection"><Icon name="check" size={12}/></span>
                        </span>
                        <span className="block px-3 pb-3 pt-1 text-xs text-muted">
                          {u.num_files.toLocaleString("vi-VN")} ảnh · {u.linked_upload_id ? "Có GT" : "Chưa có GT"}
                        </span>
                      </button>
                    ))}
                  </div>
                  {(images.data?.length ?? 0) > 4 && <select aria-label="Tất cả bộ ảnh" value={selectedImagesId}
                    onChange={e => { setImagesId(e.target.value); setClasses([]); }} disabled={Boolean(seriesId)} className="field w-full">
                    <option value="">Tất cả bộ ảnh</option>
                    {images.data?.map(u => <option key={u.upload_id} value={u.upload_id}>{u.name || u.upload_id} · {u.num_files} ảnh</option>)}
                  </select>}
                  {selectedImagesId && <p className="text-xs text-muted">{gtId ? "Nhãn chuẩn (GT) · " + gtId : "Chưa liên kết GT. Lượt chạy này sẽ không có mAP."}</p>}
                  <div>
                    <div className="form-label"><MetricLabel k="classes" name="Lớp cần đánh giá" /></div>
                    {seriesId ? <p>{scope.join(", ") || "Tất cả lớp của series"}</p> : <ClassChips classes={classes} onChange={setClasses} />}
                  </div>
                  {gtId && <section className="space-y-3" aria-label="Đối chiếu lớp">
                    <details className="rounded-lg border border-border bg-surface-2 p-3 text-xs leading-relaxed">
                      <summary className="cursor-pointer font-medium text-accent">Cách ghép lớp GT với model</summary>
                      <p className="mt-2">Đọc lớp GT → khớp tên duy nhất → chọn các dòng còn trống → xuất nhãn theo ID GT.</p>
                      <p className="mt-1">Ghép GT 4 · person với model 0 · person sẽ xuất ID 4. Mỗi ID model chỉ dùng một lần.</p>
                      <p className="mt-1">{seriesId ? "Series cố định phạm vi lớp. Tạo series mới nếu cần bỏ lớp." : "Bỏ qua lớp sẽ loại lớp đó khỏi đánh giá và nhãn xuất của mọi model trong lượt này. GT gốc được giữ nguyên."}</p>
                    </details>
                    {gt.isLoading && <p>Đang đọc lớp GT…</p>}
                    {gt.isError && <button onClick={() => gt.refetch()}>Thử tải lại lớp GT</button>}
                    {gt.data && metadata[0]?.isSuccess && !rows.length && <p>Không có lớp GT trong phạm vi đã chọn.</p>}
                    {panels.map((panel, i) => <fieldset key={panel.key} className="min-w-0 space-y-2">
                      <legend className="break-all font-semibold">Mapping · {panel.model}</legend>
                      {!!panel.resolved.length && <>
                        <p className="text-xs text-muted">{panel.resolved.length - panel.manual - panel.missing} tự khớp · {panel.manual} thủ công · <span className={panel.missing ? "text-warn" : "text-ok"}>{panel.missing} chưa ghép</span></p>
                        <div className="grid grid-cols-2 gap-2 text-xs text-muted"><span>GT · ID đầu ra</span><span>Model · ID dự đoán</span></div>
                      </>}
                      {metadata[i].isFetching && <p>Đang đọc lớp model…</p>}
                      {metadata[i].isError && <><ErrorBanner error={metadata[i].error} /><button onClick={() => metadata[i].refetch()}>Thử tải lại lớp model</button></>}
                      {panel.resolved.map(({ name, id }) => <label key={name} className="grid grid-cols-2 items-center gap-2">
                        <span>{gt.data?.classes?.indexOf(name)} · {name}</span>
                        <select aria-label={`${panel.model}: ${name}`} className="field min-w-0 w-full" value={id ?? ""}
                          onChange={e => {
                            const next = { ...panel.mapping };
                            if (e.target.value) next[name] = Number(e.target.value);
                            else delete next[name];
                            setDrafts(prev => ({ ...prev, [panel.key]: JSON.stringify(next) }));
                          }}>
                          <option value="">{id == null ? "Chọn lớp model" : "Đặt lại tự động"}</option>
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
                        <p className="my-2 text-xs text-muted">Chỉ ghi các cặp thủ công. Khóa là tên GT, giá trị là ID model, ví dụ <code>{'{"bike": 1}'}</code>.</p>
                        <textarea className="field w-full font-mono" aria-label={`JSON · ${panel.model}`} value={panel.json}
                          onChange={e => setDrafts({ ...drafts, [panel.key]: e.target.value })} />
                      </details>
                      {panel.error && <p role="status" className="text-xs text-warn">{panel.error}</p>}
                    </fieldset>)}
                  </section>}
                </section>
                <section className="border-t border-border pt-5">
                  <div className="mb-4 flex items-center justify-between gap-2">
                    <h2 className="section-title">Mô hình <span className="ml-2 text-xs font-normal text-muted">{selectedModels.length} / 2</span></h2>
                    <button className="action" onClick={() => setUploadOpen(true)}>+ Tải mô hình lên</button>
                  </div>
                  {models.error && <ErrorBanner error={models.error}/>}
                  {models.data?.models?.length === 0 && <p className="text-muted">Chọn model .pt, .onnx hoặc ZIP dự đoán.</p>}
                  <div className="divide-y divide-border overflow-hidden rounded-lg bg-surface ring-1 ring-border">
                    {models.data?.models?.map((m) => {
                      const checked = selectedModels.includes(m.name);
                      const full = !checked && selectedModels.length >= 2;
                      const slot = slotOf(m.name);
                      return (
                        <label
                          key={m.name}
                          className={`group relative flex focus-within:ring-2 focus-within:ring-inset focus-within:ring-accent cursor-pointer items-center gap-3 px-4 py-3 transition-all duration-150 ${
                            checked
                              ? "bg-accent/[0.06]"
                              : "hover:bg-surface-2"
                          } ${full ? "opacity-45" : ""}`}
                        >
                          <input
                            type="checkbox"
                            className="sr-only"
                            checked={checked}
                            disabled={full}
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
                              slot ? "border-transparent text-bg" : "border-transparent bg-accent/10 text-accent"
                            }`}
                            style={slot ? { background: slotColor(slot === "A" ? 0 : 1) } : undefined}
                          >
                            {slot ?? <Icon name="model" size={14} />}
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="block truncate font-mono text-[12.5px] text-fg">
                              {m.display_name ?? m.name}
                            </span>
                            <span className="block text-[11px] text-muted">{m.type.toUpperCase()} · {m.size_mb.toFixed(1)} MB</span>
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
                  </div>
                  {profiles.error && <ErrorBanner error={profiles.error} />}
                  {selectedModels.map((name, i) => {
                    const choices = options(name);
                    const selected = choices.find(p => p.id === runnerFor(name));
                    return <div key={name} className="mt-3">
                      <label className="form-label break-all" htmlFor={`runner-${i}`}>Runner · {name}</label>
                      <select id={`runner-${i}`} className="field w-full" value={runnerFor(name) ?? ""}
                        aria-describedby={`runner-guide-${i}`}
                        onChange={e => setRunners({ ...runners, [name]: e.target.value as Framework })}>
                        {choices.map(p => <option key={p.id} value={p.id}>{p.label}</option>)}
                      </select>
                      {selected && <div id={`runner-guide-${i}`} aria-live="polite"
                        className="mt-2 space-y-1.5 rounded-lg border border-border bg-surface-2/60 p-3 text-xs leading-relaxed text-fg-dim">
                        {selected.hint && selected.benefit && selected.limitation ? <>
                        <p>{selected.hint}</p>
                        <p><strong className="font-medium text-ok">Ưu điểm</strong> · {selected.benefit}</p>
                        <p><strong className="font-medium text-warn">Hạn chế</strong> · {selected.limitation}</p>
                        </> : <p>API chưa cung cấp hướng dẫn runner. Khởi động lại backend rồi <button type="button" className="text-accent underline" onClick={() => profiles.refetch()}>tải lại hướng dẫn</button>.</p>}
                      </div>}
                    </div>;
                  })}
                </section>
              </div>
              <Card className="lg:sticky lg:top-5" title="Cấu hình chạy" icon="benchmark" bodyClassName="!p-0">
                <div className="p-5">
                  {!thresholdsValid && !seriesId && <p role="alert" className="text-warn text-xs">Cần 0 ≤ eval_conf ≤ conf_threshold ≤ 1.</p>}
                  <div className="grid grid-cols-2 gap-3">
                    <label className="block">
                      <span className="form-label"><MetricLabel k="conf_threshold" name="Ngưỡng xuất nhãn" /></span>
                      <input
                        type="number"
                        step="0.01"
                        value={confThreshold}
                        onChange={(e) => setConfThreshold(+e.target.value)}
                        className="w-full field font-mono"
                      />
                    </label>
                    <label className="block">
                      <span className="form-label"><MetricLabel k="eval_conf" name="Ngưỡng đánh giá" /></span>
                      <input
                        type="number"
                        step="0.001"
                        value={evalConf}
                        onChange={(e) => setEvalConf(+e.target.value)}
                        className="w-full field font-mono"
                      />
                    </label>
                    <label className="block">
                      <span className="form-label"><MetricLabel k="iou_threshold" name="IoU lọc trùng" /></span>
                      <input
                        type="number"
                        step="0.01"
                        value={iouThreshold}
                        onChange={(e) => setIouThreshold(+e.target.value)}
                        className="w-full field font-mono"
                      />
                    </label>
                    <label className="block">
                      <span className="form-label"><MetricLabel k="correction_iou" name="IoU sửa nhãn" /></span>
                      <input
                        type="number"
                        step="0.01"
                        value={correctionIou}
                        onChange={(e) => setCorrectionIou(+e.target.value)}
                        className="w-full field font-mono"
                      />
                    </label>
                    <label className="col-span-2 block">
                      <span className="form-label"><MetricLabel k="device" name="Thiết bị" /></span>
                      <input
                        disabled={selectedModels.length > 0 && selectedModels.every(name => /\.(zip|api)$/.test(name))}
                        value={device}
                        onChange={(e) => setDevice(e.target.value)}
                        className="w-full field font-mono"
                      />
                    </label>
                  </div>

                </div>
                <div className="space-y-3 border-t border-border p-5">
                  <label className="block">
                    <span className="form-label">Series</span>
                    <select value={seriesId} onChange={(e) => setSeriesId(e.target.value)} className="w-full field">
                      <option value="">Chạy riêng</option>
                      {seriesList.data?.items.map((s) => <option key={s.id} value={s.id}>{s.name} · {s.id}</option>)}
                    </select>
                  </label>
                  {!seriesId && <details>
                    <summary className="cursor-pointer text-xs font-medium text-accent">+ Tạo series mới</summary>
                    <p className="mt-2 text-xs text-muted">Chọn bộ ảnh đã liên kết GT để theo dõi nhiều lượt chạy.</p>
                    <label className="my-3 block">
                    <span className="form-label">Tên series mới</span>
                    <input value={seriesName} onChange={(e) => setSeriesName(e.target.value)} placeholder="Benchmark series" className="w-full field" />
                  </label>
                  <Button className="w-full" onClick={startSeries} disabled={!thresholdsValid || createSeries.isPending || !imagesId || !linkedGtId || Boolean(seriesId)}>
                    <Icon name="plus" size={14} />
                    Tạo series
                  </Button>
                  </details>}
                  {seriesId && <label className="block">
                    <span className="form-label">Slot khi chạy 1 model</span>
                    <select value={singleSlot} onChange={(e) => setSingleSlot(e.target.value)} className="w-full field">
                      <option value="A">A</option><option value="B">B</option>
                    </select>
                  </label>}

                  {seriesList.error && <ErrorBanner error={seriesList.error} />}
                </div>
                {managed && <label className="block px-5 pb-4">
                  <span className="form-label">Khóa người gửi · chạy mẫu mô phỏng</span>
                  <input type="password" autoComplete="off" className="field w-full" value={imageKey} onChange={e=>setImageKey(e.target.value)}/>
                </label>}
                {/* Thanh hành động */}
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-b-xl border-t border-border bg-surface-2/40 px-5 py-3.5">
                  <div className="min-w-0 text-xs">
                    {!canRun ? (
                      <HintText>
                        Chọn bộ ảnh và ít nhất một mô hình.
                      </HintText>
                    ) : (
                      <div className="flex flex-wrap items-center gap-1.5 text-muted">
                        {mappingReady ? "Sẵn sàng chạy" : "Kiểm tra cấu hình và mapping"}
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
                      create.isPending || (managed && !imageKey) || !mappingReady || (seriesId !== "" && !seriesDetail.data) || (!seriesId && !imagesId) || selectedModels.length < 1
                    }
                    className="w-full"
                  >
                    {create.isPending ? (
                      <SvgStatus state="running" size={14} />
                    ) : (
                      <Icon name="play" size={13} className="fill-current" />
                    )}
                    Chạy benchmark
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
            </div>
          ) : <Card title={labels.progress} icon="terminal">
            <div className="mb-4 flex items-center gap-3">
              {currentJob >= 0 && <p>Job {currentJob + 1}/{jobIds.length}</p>}
              {!groupId && <p>Chưa có lượt chạy. Mở tab Cấu hình và chạy để bắt đầu.</p>}
              {groupId && !jobIds.length && <p>{groupList.isFetching ? "Đang nạp lượt chạy…" : "Không tìm thấy job cho lượt này."}</p>}
            </div>
            {groupList.error && <ErrorBanner error={groupList.error} />}
            <div className={`grid grid-cols-1 gap-3 ${jobIds.length > 1 ? "lg:grid-cols-2" : ""}`}>
              {jobs.map((job) => <JobProgress key={job.job_id} job={job}
                onCancel={(id) => cancel.mutateAsync(id).catch(() => undefined)} />)}
            </div>
            {allDone && jobs.length > 0 && <div className="mt-5">
              {compareBenchmark && groupId ? <SeriesResults key={groupId} benchmarkId={compareBenchmark} groupId={groupId} />
                : jobs.length === 1 && jobs[0].status === "done" ? <ComparisonView jobs={[]} jobId={jobs[0].job_id} />
                : groupCompare.data ? <ComparisonView jobs={groupCompare.data.jobs} /> : null}
              {groupCompare.data?.warnings?.map(w => <p key={w.message} className="text-warn">{w.message}</p>)}
              {groupCompare.error && <ErrorBanner error={groupCompare.error} />}
              {groupCompare.isLoading && <p>Đang nạp kết quả…</p>}
              <Link to={jobs.length === 1 ? "/workspace?job=" + jobs[0].job_id : "/workspace"} className="mt-3 inline-block text-accent">Duyệt nhãn dự đoán ↗</Link>
            </div>}
          </Card>}
          </Tabs>

          <Modal
            open={uploadOpen}
            onClose={() => setUploadOpen(false)}
            title="Tải mô hình lên"
          >
            <div className="space-y-4">
              <label className="block">
                <span className="form-label">Tên hiển thị</span>
                <input
                  className="w-full field"
                  placeholder="Tên mô hình"
                  value={modelDn}
                  onChange={(e) => setModelDn(e.target.value)}
                />
              </label>
              <UploadForm pickers={[{ label: "Model (.pt, .onnx) hoặc dự đoán (.zip)", accept: ".pt,.onnx,.zip", limit: 1 }]}
                send={async ([[file]], transfer) => {
                  const model = await uploadModel.mutateAsync({ file, displayName: modelDn || null, transfer });
                  return `${model.name} · 1 file`;
                }} />
              <p className="text-xs text-warn">Chỉ tải model từ nguồn tin cậy. Xem quy cách ZIP trong Thư viện → Mô hình.</p>
            </div>
          </Modal>
        </ErrorBoundary>
      </div>
    </div>
  );
}
