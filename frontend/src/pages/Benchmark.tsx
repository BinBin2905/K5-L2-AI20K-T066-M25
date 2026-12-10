// Benchmark: chạy job, hiển thị tiến trình + ComparisonView.
import { useEffect, useState } from "react";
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

function ClassChips({
  classes,
  onChange,
}: {
  classes: string[];
  onChange: (c: string[]) => void;
}) {
  const [input, setInput] = useState("");
  return (
    <div className="flex flex-wrap gap-1 items-center border border-border rounded p-1 bg-surface-2">
      {classes.map((c) => (
        <span
          key={c}
          className="bg-surface border border-border rounded px-2 py-0.5 text-xs flex items-center gap-1"
        >
          {c}
          <button
            onClick={() => onChange(classes.filter((x) => x !== c))}
            className="text-danger"
          >
            ×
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
        className="flex-1 min-w-[100px] bg-transparent outline-none text-xs"
        placeholder="class rồi Enter…"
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

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <Badge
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
        <span className="font-mono text-xs">{job.model}</span>
        <span className="text-xs text-muted">{job.job_id}</span>
      </div>
      <ProgressBar
        percent={job.progress.percent ?? 0}
        label={`${job.progress.done}/${job.progress.total} · processed=${job.counters.processed} failed=${job.counters.failed} missing_gt=${job.counters.missing_gt}`}
      />
      {(job.status === "queued" || job.status === "running") && (
        <div>
          <Button
            size="sm"
            variant="danger"
            onClick={() => onCancel(job.job_id)}
          >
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
      <details className="text-xs">
        <summary className="cursor-pointer text-muted">Log (200 dòng)</summary>
        <pre className="bg-black/40 p-2 rounded max-h-48 overflow-auto mt-1 whitespace-pre-wrap text-[11px]">
          {logs || "…"}
        </pre>
      </details>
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

  return (
    <div className="p-4 space-y-4">
      <h1 className="text-xl font-semibold">Benchmark</h1>
      <PageGuide pageId="benchmark" />
      <WorkflowStepper />
      <ErrorBoundary>
        <Card title="Lượt so sánh">
          <div className="flex flex-wrap items-end gap-2 text-xs">
            <label>Series
              <select value={seriesId} onChange={(e) => setSeriesId(e.target.value)} className="block bg-surface-2 border border-border rounded px-2 py-1">
                <option value="">Chạy riêng, không lưu lượt</option>
                {seriesList.data?.items.map((s) => <option key={s.id} value={s.id}>{s.name} · {s.id}</option>)}
              </select>
            </label>
            <label>Tên series mới
              <input value={seriesName} onChange={(e) => setSeriesName(e.target.value)} className="block bg-surface-2 border border-border rounded px-2 py-1" />
            </label>
            <Button size="sm" onClick={startSeries} disabled={createSeries.isPending || !imagesId || !linkedGtId || Boolean(seriesId)}>Tạo series từ images + GT đã chọn</Button>
            {seriesId && <label>Slot khi chạy 1 model
              <select value={singleSlot} onChange={(e) => setSingleSlot(e.target.value)} className="block bg-surface-2 border border-border rounded px-2 py-1">
                <option value="A">A</option><option value="B">B</option>
              </select>
            </label>}
          </div>
          {seriesList.error && <ErrorBanner error={seriesList.error} />}
        </Card>
        <Card title="Chạy benchmark">
          <div className="grid gap-3 md:grid-cols-2 text-xs">
            <div className="space-y-2">
              <label className="block">
                Images upload
                <select
                  value={selectedImagesId}
                  onChange={(e) => setImagesId(e.target.value)}
                  disabled={Boolean(seriesId)}
                  className="mt-1 w-full bg-surface-2 border border-border rounded px-2 py-1"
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
                GT upload (không bắt buộc)
                <select
                  value={gtId}
                  disabled
                  className="mt-1 w-full bg-surface-2 border border-border rounded px-2 py-1"
                >
                  <option value="">— không có (mAP null) —</option>
                  {gt.data?.filter((u) => u.linked_upload_id === selectedImagesId).map((u) => (
                    <option key={u.upload_id} value={u.upload_id}>
                      {u.upload_id} · {u.num_files} files
                    </option>
                  ))}
                </select>
              </label>
              {!gtId && (
                <div className="mt-1">
                  <Badge tone="warn">
                    Không GT → mAP & correction_rate = null
                  </Badge>
                </div>
              )}
              <div>
                <div className="text-muted mb-1">
                  <MetricLabel k="classes" />
                </div>
                <ClassChips classes={classes} onChange={setClasses} />
              </div>
              <label className="block">
                <MetricLabel k="class_map" /> JSON (tuỳ chọn)
                <textarea
                  value={classMapJson}
                  onChange={(e) => setClassMapJson(e.target.value)}
                  placeholder='{"pedestrian": 0}'
                  className="mt-1 w-full h-20 bg-surface-2 border border-border rounded px-2 py-1 font-mono text-[11px]"
                />
              </label>
            </div>
            <div className="space-y-2">
              <div>
                <div className="text-muted mb-1">
                  <MetricLabel k="slot" /> Models ({selectedModels.length}/2)
                </div>
                {models.data?.models?.length === 0 && (
                  <EmptyState title="Chưa có model" hint="Upload bên dưới" />
                )}
                {models.data?.models?.map((m) => (
                  <label key={m.name} className="flex items-center gap-2 py-1">
                    <input
                      type="checkbox"
                      checked={selectedModels.includes(m.name)}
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
                    <span className="font-mono">
                      {m.display_name ?? m.name}
                    </span>
                    <Badge tone="muted">{m.type}</Badge>
                  </label>
                ))}
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setUploadOpen(true)}
                >
                  + Upload model
                </Button>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <label>
                  <MetricLabel k="conf_threshold" />
                  <input
                    type="number"
                    step="0.01"
                    value={confThreshold}
                    onChange={(e) => setConfThreshold(+e.target.value)}
                    className="w-full bg-surface-2 border border-border rounded px-2 py-1"
                  />
                </label>
                <label>
                  <MetricLabel k="eval_conf" />
                  <input
                    type="number"
                    step="0.001"
                    value={evalConf}
                    onChange={(e) => setEvalConf(+e.target.value)}
                    className="w-full bg-surface-2 border border-border rounded px-2 py-1"
                  />
                </label>
                <label>
                  <MetricLabel k="iou_threshold" />
                  <input
                    type="number"
                    step="0.01"
                    value={iouThreshold}
                    onChange={(e) => setIouThreshold(+e.target.value)}
                    className="w-full bg-surface-2 border border-border rounded px-2 py-1"
                  />
                </label>
                <label>
                  <MetricLabel k="correction_iou" />
                  <input
                    type="number"
                    step="0.01"
                    value={correctionIou}
                    onChange={(e) => setCorrectionIou(+e.target.value)}
                    className="w-full bg-surface-2 border border-border rounded px-2 py-1"
                  />
                </label>
                <label className="col-span-2">
                  <MetricLabel k="device" />
                  <input
                    value={device}
                    onChange={(e) => setDevice(e.target.value)}
                    className="w-full bg-surface-2 border border-border rounded px-2 py-1"
                  />
                </label>
              </div>
              <div className="pt-2">
                <Button
                  variant="primary"
                  onClick={run}
                  disabled={
                    create.isPending || (!seriesId && !imagesId) || selectedModels.length < 1
                  }
                >
                  Chạy
                </Button>
                {((!seriesId && !imagesId) || selectedModels.length < 1) && (
                  <HintText tone="warn">
                    Chọn bộ ảnh và ít nhất 1 model để chạy.
                  </HintText>
                )}
              </div>
              {create.error && (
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
              )}
            </div>
          </div>
        </Card>

        {jobIds.length > 0 && (
          <Card title="Tiến trình">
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
              {jobs.length === 0 && <div className="skeleton h-24" />}
            </div>
            {allDone && jobIds.length === 2 && !compareNow && (
              <Button
                size="sm"
                variant="primary"
                className="mt-3"
                onClick={() => setCompareNow(true)}
              >
                Xem so sánh
              </Button>
            )}
            {allDone && jobIds.length === 2 && groupId && (
              <div className="mt-3">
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
              <div className="mt-3 text-xs">
                {singleResult.error && <ErrorBanner error={singleResult.error} />}
                {singleResult.data && <div className="space-y-1">
                  <div>mAP: {singleResult.data.summary.mAP ?? "–"}</div>
                  <div>Correction rate: {singleResult.data.summary.correction_rate ?? "–"}</div>
                  <Link to="/workspace" className="text-accent underline">Xem prelabel trong Workspace</Link>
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
          <div className="space-y-2 text-xs">
            <input
              type="file"
              accept=".pt"
              onChange={(e) => setModelFile(e.target.files?.[0] ?? null)}
            />
            <input
              className="w-full bg-surface-2 border border-border rounded px-2 py-1"
              placeholder="display_name"
              value={modelDn}
              onChange={(e) => setModelDn(e.target.value)}
            />
            <Button
              size="sm"
              variant="primary"
              disabled={!modelFile}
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
              Upload
            </Button>
          </div>
        </Modal>
      </ErrorBoundary>
    </div>
  );
}
