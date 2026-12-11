// Workspace: chọn job done, xem ảnh, review annotation.
import { useEffect, useMemo, useState, useRef } from "react";
import {
  useJobResult,
  useJobs,
  useUploadFiles,
  useUploadDetail,
} from "../hooks/useQueries";
import { fetchJobFileText, jobFilePath } from "../api/jobs";
import { getJob } from "../api/jobs";
import { fetchUploadFileText, uploadFileUrl } from "../api/uploads";
import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import {
  AnnotationCanvas,
  type CanvasBox,
} from "../components/konva/AnnotationCanvas";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { parseYolo, serializeYolo, type YoloBox } from "../lib/yolo";
import type { PerImage, JobDetailResponse } from "../api/schema";
import { PageGuide } from "../components/ui/PageGuide";
import { HintText } from "../components/ui/HintText";
import { MetricLabel } from "../components/ui/MetricLabel";
import { PageHeader } from "../components/ui/PageHeader";
import { Icon } from "../components/ui/Icon";
import { classColor } from "../lib/colors";

// Fix type của useJobDetail trả về
function useJobDetail(id: string | null) {
  return useQuery<JobDetailResponse>({
    queryKey: ["jobs", "detail", id],
    queryFn: () => getJob(id as string),
    enabled: Boolean(id),
  });
}

function ImageReview({
  jobId,
  imagesUploadId,
  gtUploadId,
  prelabelStem,
  gtClasses,
  modelClasses,
  perImage,
}: {
  jobId: string;
  imagesUploadId: string;
  gtUploadId: string | null;
  prelabelStem: string;
  gtClasses: Record<string, string>;
  modelClasses: Record<string, string>;
  perImage: PerImage[];
}) {
  const canvasArea = useRef<HTMLDivElement>(null);
  const [canvasWidth, setCanvasWidth] = useState(320);
  const [offset, setOffset] = useState(0);
  const limit = 50;
  const files = useUploadFiles(imagesUploadId, offset, limit);
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
  const [gtBoxes, setGtBoxes] = useState<YoloBox[]>([]);
  const [predBoxes, setPredBoxes] = useState<CanvasBox[]>([]);
  const [showGt, setShowGt] = useState(true);
  const [showPred, setShowPred] = useState(true);
  const [showPreview, setShowPreview] = useState(true);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [previewFlat, setPreviewFlat] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  const currentFile =
    selectedIdx !== null ? files.data?.items?.[selectedIdx] : undefined;
  const previewKey = `${jobId}/${currentFile?.name ?? ""}`;

  const renderCanvas = !!currentFile && (!showPreview || previewError === previewKey);
  useEffect(() => {
    const area = canvasArea.current;
    if (!renderCanvas || !area) return;
    const resize = new ResizeObserver(([entry]) => {
      setCanvasWidth(Math.max(1, Math.min(960, Math.floor(entry.contentRect.width))));
    });
    resize.observe(area);
    return () => resize.disconnect();
  }, [renderCanvas]);

  // Load annotations
  useEffect(() => {
    if (!currentFile) {
      return;
    }
    let cancelled = false;
    (async () => {
      const relPath = currentFile.name;
      const stem = relPath.replace(/\.[^.]+$/, "");
      const baseStem = stem.split("/").pop() ?? stem;
      // GT
      if (gtUploadId) {
        const t = await fetchUploadFileText(gtUploadId, `gt_yolo/${stem}.txt`)
          ?? await fetchUploadFileText(gtUploadId, `gt_yolo/${baseStem}.txt`)
          ?? await fetchUploadFileText(gtUploadId, `${stem}.txt`)
          ?? await fetchUploadFileText(gtUploadId, `${baseStem}.txt`);
        if (!cancelled) setGtBoxes(t ? parseYolo(t) : []);
      } else if (!cancelled) setGtBoxes([]);
      // Pred
      const predPath = `${prelabelStem}_prelabel/${stem}.txt`;
      const t2 = await fetchJobFileText(jobId, predPath);
      if (!cancelled) {
        const boxes = t2 ? parseYolo(t2) : [];
        setPredBoxes(
          boxes.map((b, i) => ({
            ...b,
            id: `p_${i}`,
            status: "pending" as const,
          })),
        );
        setDirty(false);
      }
    })().catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [currentFile, gtUploadId, jobId, prelabelStem]);

  function exportYolo() {
    const keep = predBoxes.filter((b) => b.status !== "rejected");
    const text = serializeYolo(keep);
    const blob = new Blob([text], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(currentFile?.name ?? "out").replace(/\.[^.]+$/, "")}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const accepted = predBoxes.filter((b) => b.status === "accepted").length;
  const rejected = predBoxes.filter((b) => b.status === "rejected").length;

  return (
    <div className="grid lg:grid-cols-[280px_minmax(0,1fr)]">
      {/* Danh sách ảnh */}
      <aside className="flex flex-col border-b border-border lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between gap-2 border-b border-border px-3 py-2.5">
          <span className="font-mono text-[11px] text-muted">
            <span className="text-fg-dim">
              {offset + 1}–{offset + (files.data?.items?.length ?? 0)}
            </span>{" "}
            / {files.data?.total ?? "?"}
          </span>
          <div className="flex gap-1">
            <Button
              size="sm"
              variant="ghost"
              className="!h-6 !px-1.5"
              onClick={() => setOffset(Math.max(0, offset - limit))}
              disabled={offset === 0}
              aria-label="Trang trước"
            >
              <Icon name="chevron-left" size={14} />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="!h-6 !px-1.5"
              onClick={() => setOffset(offset + limit)}
              disabled={(files.data?.total ?? 0) <= offset + limit}
              aria-label="Trang sau"
            >
              <Icon name="chevron-right" size={14} />
            </Button>
          </div>
        </div>
        <div className="max-h-[640px] flex-1 overflow-auto p-1.5">
          {files.isLoading && (
            <div className="space-y-1.5 p-1">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="skeleton h-9" />
              ))}
            </div>
          )}
          {files.data?.items?.map((f, i) => {
            const pi = perImage.find((p) => p.file === f.name);
            const active = selectedIdx === i;
            return (
              <button
                type="button"
                key={f.name}
                onClick={() => setSelectedIdx(i)}
                className={`relative mb-0.5 block w-full rounded-md px-2.5 py-2 text-left transition-colors ${
                  active
                    ? "bg-surface-3 text-fg shadow-[inset_0_0_0_1px_rgb(var(--border-strong))]"
                    : "text-fg-dim hover:bg-surface-2"
                }`}
              >
                {active && (
                  <span className="absolute inset-y-2 left-0 w-[2px] rounded-full bg-accent" />
                )}
                <div className="flex items-center justify-between gap-2">
                  <span className="flex min-w-0 items-center gap-2">
                    <Icon
                      name="image"
                      size={13}
                      className={active ? "text-accent" : "text-muted"}
                    />
                    <span className="truncate font-mono text-[11.5px]">
                      {f.name}
                    </span>
                  </span>
                  {pi && (
                    <Badge
                      tone={
                        pi.status === "ok"
                          ? "ok"
                          : pi.status === "failed"
                            ? "danger"
                            : "warn"
                      }
                    >
                      {pi.status}
                    </Badge>
                  )}
                </div>
                {pi?.correction_ops != null && (
                  <div className="mt-0.5 pl-[21px] font-mono text-[10px] text-muted">
                    corr_ops={pi.correction_ops}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </aside>

      {/* Khu xem & chỉnh */}
      <div className="min-w-0 space-y-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-border bg-surface-2 p-0.5">
            {[
              { v: true, label: "Preview class + score", icon: "image" as const },
              { v: false, label: "Chỉnh nhãn", icon: "edit" as const },
            ].map((o) => (
              <button
                key={o.label}
                type="button"
                onClick={() => setShowPreview(o.v)}
                className={`inline-flex h-7 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium transition-all duration-150 ${
                  showPreview === o.v
                    ? "bg-surface-3 text-fg shadow-[inset_0_0_0_1px_rgb(var(--border-strong)),0_1px_2px_rgb(0_0_0/0.4)]"
                    : "text-muted hover:text-fg-dim"
                }`}
              >
                <Icon name={o.icon} size={13} />
                {o.label}
              </button>
            ))}
          </div>
          {!showPreview && (
            <div className="flex items-center gap-1 animate-fade-in">
              {[
                { on: showGt, set: setShowGt, label: "GT", dash: true },
                { on: showPred, set: setShowPred, label: "Prediction", dash: false },
              ].map((t) => (
                <label
                  key={t.label}
                  className={`inline-flex h-8 cursor-pointer items-center gap-2 rounded-md border px-2.5 text-xs transition-colors ${
                    t.on
                      ? "border-border-strong bg-surface-2 text-fg"
                      : "border-border text-muted"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={t.on}
                    onChange={(e) => t.set(e.target.checked)}
                  />
                  <span
                    className={`w-4 border-t-2 ${t.dash ? "border-dashed" : ""} ${t.on ? "border-fg-dim" : "border-muted"}`}
                  />
                  {t.label}
                </label>
              ))}
            </div>
          )}
          <div className="ml-auto flex items-center gap-2">
            {dirty && (
              <Badge tone="warn" dot>
                Chưa lưu lên server
              </Badge>
            )}
            <Button size="sm" onClick={exportYolo} disabled={!currentFile}>
              <Icon name="download" size={14} />
              Tải YOLO .txt
            </Button>
            <HintText>
              <MetricLabel k="btn_export_txt" />
            </HintText>
          </div>
        </div>

        <div className="relative overflow-hidden rounded-lg border border-border bg-bg [background-image:linear-gradient(45deg,rgb(255_255_255/0.02)_25%,transparent_25%,transparent_75%,rgb(255_255_255/0.02)_75%),linear-gradient(45deg,rgb(255_255_255/0.02)_25%,transparent_25%,transparent_75%,rgb(255_255_255/0.02)_75%)] [background-position:0_0,8px_8px] [background-size:16px_16px]">
          {currentFile && (
            <div className="flex items-center justify-between gap-2 border-b border-border bg-surface/80 px-3 py-1.5 backdrop-blur">
              <span className="truncate font-mono text-[11px] text-fg-dim">
                {currentFile.name}
              </span>
              <span className="shrink-0 font-mono text-[10.5px] text-muted">
                {showPreview ? "preview" : `gt ${gtBoxes.length} · pred ${predBoxes.length}`}
              </span>
            </div>
          )}
          {currentFile && showPreview && previewError !== previewKey ? (
            <img
              key={previewKey}
              src={jobFilePath(jobId, `${prelabelStem}_preview_label/${previewFlat === previewKey ? currentFile.name.split("/").pop() : currentFile.name}`)}
              alt={`Preview ${currentFile.name} với tên class và score`}
              className="max-h-[540px] w-full max-w-[960px] object-contain object-left animate-fade-in"
              onError={() => {
                if (currentFile.name.includes("/") && previewFlat !== previewKey) setPreviewFlat(previewKey);
                else setPreviewError(previewKey);
              }}
            />
          ) : currentFile ? (
            <div className="min-w-0 overflow-hidden" ref={canvasArea}>
              <AnnotationCanvas
                imageUrl={uploadFileUrl(imagesUploadId, currentFile.name)}
                width={canvasWidth}
                height={Math.round(canvasWidth * 9 / 16)}
                gtBoxes={gtBoxes}
                predBoxes={predBoxes}
                classNames={{ ...gtClasses, ...modelClasses }}
                showGt={showGt}
                showPred={showPred}
                onChange={(boxes) => {
                  setPredBoxes(boxes);
                  setDirty(true);
                }}
              />
            </div>
          ) : (
            <div className="grid min-h-[360px] place-items-center p-6">
              <div className="text-center">
                <div className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-xl border border-border-strong bg-surface-2 text-muted">
                  <Icon name="image" size={22} />
                </div>
                <div className="text-[13px] font-medium text-fg-dim">
                  Chọn ảnh bên trái
                </div>
                <div className="mt-1 text-xs text-muted">
                  Ảnh sẽ hiển thị kèm box dự đoán để duyệt
                </div>
              </div>
            </div>
          )}
        </div>

        {currentFile && predBoxes.length > 0 && (
          <div className="rounded-lg border border-border">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-2">
              <span className="eyebrow !text-fg-dim">
                Box dự đoán · {predBoxes.length}
              </span>
              <span className="flex items-center gap-3 font-mono text-[11px]">
                <span className="text-ok">✓ {accepted}</span>
                <span className="text-danger">✕ {rejected}</span>
                <span className="text-muted">
                  · {predBoxes.length - accepted - rejected} chờ
                </span>
                <HintText>
                  <MetricLabel k="btn_accept_reject" />
                </HintText>
              </span>
            </div>
            <div className="max-h-72 divide-y divide-border/70 overflow-auto">
              {predBoxes.map((b, idx) => (
                <div
                  key={b.id}
                  className={`flex items-center gap-3 px-3 py-1.5 text-xs transition-colors ${
                    b.status === "rejected" ? "opacity-50" : ""
                  }`}
                >
                  <span className="w-6 font-mono text-[10.5px] text-muted">
                    {String(idx + 1).padStart(2, "0")}
                  </span>
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-sm"
                    style={{
                      background: classColor(
                        modelClasses[String(b.classId)] ??
                          gtClasses[String(b.classId)] ??
                          String(b.classId),
                      ),
                    }}
                  />
                  <span className="min-w-0 flex-1 truncate font-mono text-fg">
                    {modelClasses[String(b.classId)] ?? b.classId}
                  </span>
                  <Badge
                    tone={
                      b.status === "accepted"
                        ? "ok"
                        : b.status === "rejected"
                          ? "danger"
                          : "muted"
                    }
                  >
                    {b.status}
                  </Badge>
                  <div className="flex gap-1">
                    <Button
                      size="sm"
                      variant="ghost"
                      className={`!h-6 !px-2 ${b.status === "accepted" ? "!bg-ok/15 !text-ok" : "hover:!text-ok"}`}
                      onClick={() =>
                        setPredBoxes(
                          predBoxes.map((x) =>
                            x.id === b.id
                              ? { ...x, status: "accepted" as const }
                              : x,
                          ),
                        )
                      }
                    >
                      <Icon name="check" size={12} strokeWidth={2.4} />
                      Accept
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className={`!h-6 !px-2 ${b.status === "rejected" ? "!bg-danger/15 !text-danger" : "hover:!text-danger"}`}
                      onClick={() =>
                        setPredBoxes(
                          predBoxes.map((x) =>
                            x.id === b.id
                              ? { ...x, status: "rejected" as const }
                              : x,
                          ),
                        )
                      }
                    >
                      <Icon name="x" size={12} strokeWidth={2.4} />
                      Reject
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  const jobs = useJobs({ status: "done", limit: 50 });
  const [jobId, setJobId] = useState<string | null>(null);
  const result = useJobResult(jobId);
  const detail = useJobDetail(jobId);

  const prelabelStem = useMemo(() => {
    const m = detail.data?.model;
    return m ? m.replace(/\.[^.]+$/, "") : "";
  }, [detail.data]);

  const imagesUploadId = detail.data?.config?.images_upload_id;
  const gtUploadId = detail.data?.config?.gt_upload_id ?? null;
  const gtDetail = useUploadDetail(gtUploadId);

  const gtClasses: Record<string, string> = useMemo(() => {
    const cls = gtDetail.data?.classes ?? [];
    const map: Record<string, string> = {};
    cls.forEach((c, i) => {
      map[String(i)] = c;
    });
    return map;
  }, [gtDetail.data]);

  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        step="Bước 03 · Đánh giá"
        icon="workspace"
        title="Workspace"
        description="Duyệt nhãn dự đoán trên từng ảnh: so với GT, chấp nhận hoặc loại box, chỉnh khung và xuất file YOLO."
      />
      <div className="stagger space-y-5">
        <PageGuide pageId="workspace" />
        <ErrorBoundary>
          <div className="space-y-5">
            <Card
              title="Chọn job done"
              icon="layers"
              tone="accent-2"
              subtitle="Chỉ hiển thị các job đã chạy xong"
              right={
                <Badge tone="muted">{jobs.data?.items.length ?? 0} job</Badge>
              }
            >
              {jobs.error && <div className="mb-4"><ErrorBanner error={jobs.error} /></div>}
              {jobs.isLoading && (
                <div className="flex gap-2">
                  {[0, 1, 2].map((i) => (
                    <div key={i} className="skeleton h-14 w-56" />
                  ))}
                </div>
              )}
              {jobs.data?.items.length === 0 && (
                <EmptyState
                  icon="layers"
                  title="Không có job done"
                  hint="Bước tiếp theo: chạy job ở Benchmark. Ví dụ: yolo26m trên bdd_val_200."
                />
              )}
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {jobs.data?.items.map((j) => {
                  const active = jobId === j.job_id;
                  const seriesTone = j.series_id ? classColor(j.series_id) : undefined;
                  return (
                    <button
                      type="button"
                      key={j.job_id}
                      onClick={() => setJobId(j.job_id)}
                      aria-pressed={active}
                      style={seriesTone ? {
                        borderInlineStart: `4px solid ${seriesTone}`,
                        backgroundColor: `color-mix(in srgb, ${seriesTone} ${active ? 19 : 10}%, transparent)`,
                      } : undefined}
                      className={`group flex items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-all duration-150 ${
                        active
                          ? "border-accent/50 bg-accent/[0.06] shadow-[0_0_0_3px_rgb(var(--accent)/0.08)]"
                          : "border-border bg-surface-2/40 hover:border-border-strong hover:bg-surface-2"
                      }`}
                    >
                      <span
                        className={`grid h-8 w-8 shrink-0 place-items-center rounded-md border transition-colors ${
                          active
                            ? "border-accent/40 bg-accent/15 text-accent"
                            : "border-border bg-surface-3 text-muted group-hover:text-fg-dim"
                        }`}
                      >
                        <Icon name="model" size={15} />
                      </span>
                      <span className="min-w-0">
                        <span className="block truncate font-mono text-[12.5px] text-fg">
                          {j.model}
                        </span>
                        <span className="block truncate font-mono text-[10.5px] text-muted">
                          {j.job_id}
                        </span>
                        {j.series_id && <span className="block truncate text-xs text-fg-dim" title={j.series_id}>
                          Series · {j.series_id}
                        </span>}
                      </span>
                    </button>
                  );
                })}
              </div>
            </Card>

            {jobId && result.error && <ErrorBanner error={result.error} />}
            {jobId && detail.error && <ErrorBanner error={detail.error} />}
            {jobId && (result.isLoading || detail.isLoading) && (
              <div className="skeleton h-[420px]" />
            )}
            {jobId && result.data && detail.data && imagesUploadId && (
              <Card
                title={
                  <span className="flex items-center gap-2">
                    Review
                    <span className="font-mono text-[12px] font-normal text-muted">
                      {detail.data.model}
                    </span>
                  </span>
                }
                icon="workspace"
                className="animate-fade-up"
                tone="accent"
                bodyClassName="!p-0"
              >
                <ImageReview
                  jobId={jobId}
                  imagesUploadId={imagesUploadId}
                  gtUploadId={gtUploadId}
                  prelabelStem={prelabelStem}
                  gtClasses={gtClasses}
                  modelClasses={result.data.class_resolution.model_classes ?? {}}
                  perImage={result.data.per_image ?? []}
                />
              </Card>
            )}
          </div>
        </ErrorBoundary>
      </div>
    </div>
  );
}
