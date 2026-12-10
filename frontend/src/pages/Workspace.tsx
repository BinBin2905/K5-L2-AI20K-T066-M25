// Workspace: chọn job done, xem ảnh, review annotation.
import { useEffect, useMemo, useState } from "react";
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

  return (
    <div className="grid gap-3 md:grid-cols-[260px_1fr]">
      <div className="space-y-2">
        <div className="flex gap-1 items-center text-xs">
          <Button
            size="sm"
            onClick={() => setOffset(Math.max(0, offset - limit))}
            disabled={offset === 0}
          >
            ‹
          </Button>
          <span>
            {offset + 1}–{offset + (files.data?.items?.length ?? 0)} /{" "}
            {files.data?.total ?? "?"}
          </span>
          <Button
            size="sm"
            onClick={() => setOffset(offset + limit)}
            disabled={(files.data?.total ?? 0) <= offset + limit}
          >
            ›
          </Button>
        </div>
        <div className="max-h-[600px] overflow-auto border border-border rounded">
          {files.data?.items?.map((f, i) => {
            const pi = perImage.find((p) => p.file === f.name);
            return (
              <button
                key={f.name}
                onClick={() => setSelectedIdx(i)}
                className={`block w-full text-left px-2 py-1 text-xs border-b border-border ${selectedIdx === i ? "bg-surface-2" : ""}`}
              >
                <div className="flex justify-between items-center gap-2">
                  <span className="truncate">{f.name}</span>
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
                  <div className="text-[10px] text-muted">
                    corr_ops={pi.correction_ops}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </div>
      <div className="space-y-2">
        <div className="flex items-center gap-2 text-xs flex-wrap">
          <Button size="sm" variant={showPreview ? "primary" : "ghost"} onClick={() => setShowPreview(true)}>Preview class + score</Button>
          <Button size="sm" variant={showPreview ? "ghost" : "primary"} onClick={() => setShowPreview(false)}>Chỉnh nhãn</Button>
          {!showPreview && <label>
            <input
              type="checkbox"
              checked={showGt}
              onChange={(e) => setShowGt(e.target.checked)}
            />{" "}
            GT
          </label>}
          {!showPreview && <label>
            <input
              type="checkbox"
              checked={showPred}
              onChange={(e) => setShowPred(e.target.checked)}
            />{" "}
            Prediction
          </label>}
          {dirty && <Badge tone="warn">Chưa lưu lên server</Badge>}
          <Button size="sm" onClick={exportYolo} disabled={!currentFile}>
            Tải YOLO .txt
          </Button>
          <HintText>
            <MetricLabel k="btn_export_txt" />
          </HintText>
        </div>
        {currentFile && showPreview && previewError !== previewKey ? (
          <img
            src={jobFilePath(jobId, `${prelabelStem}_preview_label/${previewFlat === previewKey ? currentFile.name.split("/").pop() : currentFile.name}`)}
            alt={`Preview ${currentFile.name} với tên class và score`}
            className="w-full max-w-[960px] max-h-[540px] object-contain object-left"
            onError={() => {
              if (currentFile.name.includes("/") && previewFlat !== previewKey) setPreviewFlat(previewKey);
              else setPreviewError(previewKey);
            }}
          />
        ) : currentFile ? (
          <AnnotationCanvas
            imageUrl={uploadFileUrl(imagesUploadId, currentFile.name)}
            width={960}
            height={540}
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
        ) : (
          <EmptyState title="Chọn ảnh bên trái" />
        )}
        {currentFile && predBoxes.length > 0 && (
          <div className="space-y-1">
            {predBoxes.map((b) => (
              <div key={b.id} className="flex items-center gap-2 text-xs">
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
                <span className="font-mono">
                  {modelClasses[String(b.classId)] ?? b.classId}
                </span>
                <Button
                  size="sm"
                  variant="ghost"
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
                  Accept
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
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
                  Reject
                </Button>
                <HintText>
                  <MetricLabel k="btn_accept_reject" />
                </HintText>
              </div>
            ))}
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
    <div className="p-4 space-y-4">
      <h1 className="text-xl font-semibold">Workspace</h1>
      <PageGuide pageId="workspace" />
      <ErrorBoundary>
        <Card title="Chọn job done">
          {jobs.error && <ErrorBanner error={jobs.error} />}
          {jobs.data?.items.length === 0 && (
            <EmptyState
              title="Không có job done"
              hint="Bước tiếp theo: chạy job ở Benchmark. Ví dụ: yolo26m trên bdd_val_200."
            />
          )}
          <div className="flex flex-wrap gap-1">
            {jobs.data?.items.map((j) => (
              <button
                key={j.job_id}
                onClick={() => setJobId(j.job_id)}
                className={`text-xs font-mono px-2 py-1 rounded border ${jobId === j.job_id ? "bg-surface-2 border-accent" : "border-border"}`}
              >
                {j.model} · {j.job_id}
              </button>
            ))}
          </div>
        </Card>

        {jobId && result.error && <ErrorBanner error={result.error} />}
        {jobId && detail.error && <ErrorBanner error={detail.error} />}
        {jobId && result.data && detail.data && imagesUploadId && (
          <Card title={`Review · ${detail.data.model}`}>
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
      </ErrorBoundary>
    </div>
  );
}
