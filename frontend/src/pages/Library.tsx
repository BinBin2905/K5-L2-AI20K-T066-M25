// Library: uploads + models.
import { useMemo, useState } from "react";
import {
  useModels,
  useUploads,
  useUploadModel,
  useDeleteModel,
  useDeleteUpload,
  useUploadPair,
  useUploadFile,
  useUploadFromPath,
  useUploadFiles,
  useUploadDetail, // <-- Đã thêm import còn thiếu
} from "../hooks/useQueries";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Modal } from "../components/ui/Modal";
import { ProgressBar } from "../components/ui/ProgressBar";
import { useToast } from "../components/ui/Toast";
import { Table, THead, TH, TR, TD } from "../components/ui/Table";
import { fmtTime, shortSha, fmt, fmtInt } from "../lib/format";
import { uploadFileUrl } from "../api/uploads";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { PageGuide } from "../components/ui/PageGuide";
import { HintText } from "../components/ui/HintText";
import { MetricLabel } from "../components/ui/MetricLabel"; // <-- Đã sửa đường dẫn import

function UploadSection() {
  const toast = useToast();
  const images = useUploads("images", null);
  const gt = useUploads("gt", null);
  const [withGt, setWithGt] = useState(false);
  const [kind, setKind] = useState<"images" | "gt">("images");
  const [annFormat, setAnnFormat] = useState("yolo");
  const [linkedImagesId, setLinkedImagesId] = useState("");
  const [pairImages, setPairImages] = useState<File | null>(null);
  const [geometry, setGeometry] = useState<Record<string, boolean>>({
    rectangle: true,
    polygon: false,
    line: false,
  });
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [pathModal, setPathModal] = useState(false);
  const [path, setPath] = useState("");
  const pair = useUploadPair();
  const single = useUploadFile();
  const fromPath = useUploadFromPath();

  const geometryStr = useMemo(
    () =>
      Object.keys(geometry)
        .filter((k) => geometry[k])
        .join(","),
    [geometry],
  );

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setBusy(true);
    setProgress(0);
    try {
      const arr = Array.from(files);
      if (kind === "gt" && !linkedImagesId) {
        toast.push("Chọn bộ ảnh đã upload để liên kết GT", "error");
        return;
      }
      const res = await single.mutateAsync({
        kind,
        files: arr,
        linked_upload_id: kind === "gt" ? linkedImagesId : undefined,
        ann_format: annFormat,
        gt_geometry: geometryStr,
      });
      if (res.notice) toast.push(res.notice, "ok");
      toast.push(`Upload OK · ${res.num_files} file`, "ok");
      if (kind === "gt") setLinkedImagesId("");
    } catch (e) {
      toast.push((e as Error).message ?? "Lỗi upload", "error");
    } finally {
      setBusy(false);
    }
  }

  async function handlePair(imgs: File | null, gts: File | null) {
    if (!imgs || !gts) return;
    if (!imgs.name.toLowerCase().endsWith(".zip") || !gts.name.toLowerCase().endsWith(".zip")) {
      toast.push("Chọn hai file ZIP cho images và GT", "error");
      return;
    }
    setBusy(true);
    setProgress(0);
    try {
      const res = await pair.mutateAsync({
        images: [imgs],
        gt: [gts],
        ann_format: annFormat,
        gt_geometry: geometryStr,
      });
      if (res.gt.notice) toast.push(res.gt.notice, "ok");
      toast.push(
        `Pair OK: images #${res.images.num_files}, gt #${res.gt.num_files}`,
        "ok",
      );
      setPairImages(null);
    } catch (e) {
      toast.push((e as Error).message ?? "Lỗi pair upload", "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      title="Uploads"
      right={
        <Badge tone="muted">
          {images.data?.length ?? 0} images · {gt.data?.length ?? 0} gt
        </Badge>
      }
    >
      <div className="space-y-3">
        <div className="flex items-center gap-3 text-sm flex-wrap">
          <label className="flex items-center gap-1 cursor-pointer">
            <input
              type="checkbox"
              checked={withGt}
              onChange={(e) => setWithGt(e.target.checked)}
            />
            <MetricLabel k="btn_kem_gt" name="Kèm GT" />
          </label>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value as "images" | "gt")}
            className="bg-surface-2 border border-border rounded px-2 py-1"
          >
            <option value="images">images</option>
            <option value="gt">gt</option>
          </select>
          {(kind === "gt" || withGt) && (
            <div className="flex items-center gap-1">
              <MetricLabel k="ann_format" />
              <select
                value={annFormat}
                onChange={(e) => setAnnFormat(e.target.value)}
                className="bg-surface-2 border border-border rounded px-2 py-1"
              >
                {["yolo", "coco", "voc", "supervisely", "datasetninja"].map(
                  (f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ),
                )}
              </select>
            </div>
          )}
          {kind === "gt" && !withGt && (
            <label className="text-xs">Images đã upload
              <select value={linkedImagesId} onChange={(e) => setLinkedImagesId(e.target.value)} className="block bg-surface-2 border border-border rounded px-2 py-1">
                <option value="">— chọn images —</option>
                {images.data?.filter((u) => !u.linked_upload_id).map((u) => (
                  <option key={u.upload_id} value={u.upload_id}>{u.name || u.upload_id} · {u.num_files} ảnh</option>
                ))}
              </select>
            </label>
          )}
          {(kind === "gt" || withGt) &&
            (annFormat === "supervisely" || annFormat === "datasetninja") && (
              <div className="flex gap-2 text-xs items-center">
                <MetricLabel k="gt_geometry" />
                {(["rectangle", "polygon", "line"] as const).map((g) => (
                  <label key={g} className="flex items-center gap-1">
                    <input
                      type="checkbox"
                      checked={!!geometry[g]}
                      onChange={(e) =>
                        setGeometry({ ...geometry, [g]: e.target.checked })
                      }
                    />
                    {g}
                  </label>
                ))}
              </div>
            )}
        </div>

        {withGt ? (
          <div className="grid grid-cols-2 gap-2 text-xs">
            <label className="border border-dashed border-border rounded p-3">
              <div className="mb-1 text-muted">Images ZIP</div>
              <input
                type="file"
                accept=".zip"
                onChange={(e) => {
                  setPairImages(e.target.files?.[0] ?? null);
                  e.target.value = "";
                }}
                disabled={busy}
              />
            </label>
            <label className="border border-dashed border-border rounded p-3">
              <div className="mb-1 text-muted">GT ZIP</div>
              <input
                type="file"
                accept=".zip"
                onChange={(e) => {
                  if (busy) return;
                  const gtFile = e.target.files?.[0] ?? null;
                  e.target.value = "";
                  if (pairImages) handlePair(pairImages, gtFile);
                  else toast.push("Chọn ảnh trước", "error");
                }}
                disabled={busy}
              />
            </label>
          </div>
        ) : (
          <label className="block border border-dashed border-border rounded p-3 text-xs">
            <div className="mb-1 text-muted">
              Chọn file/folder (ưu tiên zip)
            </div>
            <input
              type="file"
              multiple
              onChange={(e) => handleFiles(e.target.files)}
              disabled={busy}
            />
          </label>
        )}

        {busy && (
          <ProgressBar percent={progress} label={`${progress.toFixed(0)}%`} />
        )}

        <div className="flex gap-2 text-xs">
          <Button size="sm" variant="ghost" onClick={() => setPathModal(true)}>
            Import từ đường dẫn
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              images.refetch();
              gt.refetch();
            }}
          >
            Làm mới
          </Button>
        </div>

        {images.error && <ErrorBanner error={images.error} />}
        {images.data && images.data.length === 0 && (
          <EmptyState
            title="Chưa có upload images"
            hint="Bước tiếp theo: tải ảnh .zip. Ví dụ: bdd_val_200.zip."
          />
        )}
        {images.data && images.data.length > 0 && (
          <Table>
            <THead>
              <TR>
                <TH>id</TH>
                <TH>kind</TH>
                <TH>files</TH>
                <TH>MB</TH>
                <TH>rev</TH>
                <TH>hash</TH>
              </TR>
            </THead>
            <tbody>
              {images.data.map((u) => (
                <TR key={u.upload_id}>
                  <TD className="font-mono">{u.upload_id}</TD>
                  <TD>{u.kind}</TD>
                  <TD>{fmtInt(u.num_files)}</TD>
                  <TD>{fmt(u.total_mb, 1)}</TD>
                  <TD>{u.revision}</TD>
                  <TD className="font-mono text-[10px]">
                    {shortSha(u.content_hash)}
                  </TD>
                  <TD>
                    <DeleteButton
                      id={u.upload_id}
                      onDeleted={() => images.refetch()}
                    />
                  </TD>
                </TR>
              ))}
            </tbody>
          </Table>
        )}

        <div className="mt-4">
          <div className="text-xs text-muted mb-2">GT uploads</div>
          {gt.data && gt.data.length === 0 && (
            <EmptyState
              title="Chưa có upload GT"
              hint="Bước tiếp theo: tải file GT (.zip). Ví dụ: bdd_val_200_gt.zip."
            />
          )}
          {gt.data && gt.data.length > 0 && (
            <Table>
              <THead>
                <TR>
                  <TH>id</TH>
                  <TH>format</TH>
                  <TH>files</TH>
                  <TH>conv</TH>
                </TR>
              </THead>
              <tbody>
                {gt.data.map((u) => (
                  <TR key={u.upload_id}>
                    <TD className="font-mono">{u.upload_id}</TD>
                    <TD>{u.ann_format ?? "–"}</TD>
                    <TD>{fmtInt(u.num_files)}</TD>
                    <TD>{u.converted ? "✓" : "–"}</TD>
                    <TD>
                      <DeleteButton
                        id={u.upload_id}
                        onDeleted={() => gt.refetch()}
                      />
                    </TD>
                  </TR>
                ))}
              </tbody>
            </Table>
          )}
        </div>
      </div>

      <Modal
        open={pathModal}
        onClose={() => setPathModal(false)}
        title="Import từ đường dẫn"
      >
        <div className="space-y-2">
          <input
            className="w-full bg-surface-2 border border-border rounded px-2 py-1 text-sm"
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="/path/to/folder"
          />
          <div className="flex gap-2 justify-end">
            <Button size="sm" onClick={() => setPathModal(false)}>
              Hủy
            </Button>
            <Button
              size="sm"
              variant="primary"
              onClick={async () => {
                try {
                  if (kind === "gt" && !linkedImagesId) {
                    toast.push("Chọn bộ ảnh đã upload để liên kết GT", "error");
                    return;
                  }
                  await fromPath.mutateAsync({ kind, path, linked_upload_id: kind === "gt" ? linkedImagesId : undefined, ann_format: kind === "gt" ? annFormat : undefined, gt_geometry: kind === "gt" ? geometryStr : undefined });
                  toast.push("Import OK", "ok");
                  if (kind === "gt") setLinkedImagesId("");
                  setPathModal(false);
                } catch (e) {
                  toast.push((e as Error).message ?? "Lỗi import", "error");
                }
              }}
            >
              Import
            </Button>
          </div>
        </div>
      </Modal>
    </Card>
  );
}

function DeleteButton({
  id,
  onDeleted,
}: {
  id: string;
  onDeleted: () => void;
}) {
  const del = useDeleteUpload();
  return (
    <Button
      size="sm"
      variant="danger"
      onClick={async () => {
        if (!confirm("Xóa upload này?")) return;
        try {
          await del.mutateAsync({ id, cascade: true });
          onDeleted();
        } catch (e) {
          alert((e as Error).message);
        }
      }}
    >
      Xóa
    </Button>
  );
}

function DetailPanel() {
  const [id, setId] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const limit = 50;
  const detail = useUploadDetail(id);
  const files = useUploadFiles(id, offset, limit);
  return (
    <Card
      title="Chi tiết upload"
      right={
        <input
          className="bg-surface-2 border border-border rounded px-2 py-1 text-xs font-mono"
          placeholder="upload_id"
          onChange={(e) => setId(e.target.value.trim() || null)}
        />
      }
    >
      {!id ? (
        <EmptyState title="Nhập upload_id để xem chi tiết" />
      ) : detail.error ? (
        <ErrorBanner error={detail.error} />
      ) : detail.isLoading ? (
        <div className="skeleton h-32" />
      ) : (
        detail.data && (
          <div className="space-y-2 text-xs">
            <div className="grid grid-cols-2 gap-2">
              <div>
                id: <span className="font-mono">{detail.data.upload_id}</span>
              </div>
              <div>kind: {detail.data.kind}</div>
              <div className="flex gap-1 items-center">
                <MetricLabel k="revision" />: {detail.data.revision}
              </div>
              <div className="flex gap-1 items-center">
                <MetricLabel k="content_hash" />:{" "}
                <span className="font-mono">
                  {shortSha(detail.data.content_hash)}
                </span>
              </div>
              <div>
                classes: {(detail.data.classes ?? []).join(", ") || "–"}
              </div>
              <div>
                sample:{" "}
                {(detail.data.sample_files ?? []).slice(0, 3).join(", ")}
              </div>
            </div>
            <div className="flex gap-2 items-center">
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
            {files.data && (
              <Table>
                <THead>
                  <TR>
                    <TH>name</TH>
                    <TH>KB</TH>
                    <TH>link</TH>
                  </TR>
                </THead>
                <tbody>
                  {files.data.items?.map((f) => (
                    <TR key={f.name}>
                      <TD className="font-mono">{f.name}</TD>
                      <TD>{fmt(f.size_kb, 1)}</TD>
                      <TD>
                        <a
                          className="text-accent underline"
                          href={uploadFileUrl(detail.data!.upload_id, f.name)}
                          target="_blank"
                          rel="noreferrer"
                        >
                          mở
                        </a>
                      </TD>
                    </TR>
                  ))}
                </tbody>
              </Table>
            )}
          </div>
        )
      )}
    </Card>
  );
}

function ModelSection() {
  const toast = useToast();
  const models = useModels();
  const upload = useUploadModel();
  const del = useDeleteModel();
  const [file, setFile] = useState<File | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [progress, setProgress] = useState(0);

  return (
    <Card
      title="Models"
      right={<Badge tone="muted">{models.data?.models?.length ?? 0}</Badge>}
    >
      <div className="mb-2 text-[11px] text-warn">
        ⚠ File .pt là pickle — chỉ upload file tin cậy.
      </div>
      <div className="flex gap-2 items-end text-xs mb-3 flex-wrap">
        <input
          type="file"
          accept=".pt"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <div className="flex items-center gap-1">
          <MetricLabel k="display_name" />
          <input
            className="bg-surface-2 border border-border rounded px-2 py-1"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
          />
        </div>
        <Button
          size="sm"
          variant="primary"
          disabled={!file || upload.isPending}
          onClick={async () => {
            if (!file) return;
            try {
              await upload.mutateAsync({
                file,
                displayName: displayName || null,
                onProgress: setProgress,
              });
              setFile(null);
              setDisplayName("");
              setProgress(0);
              toast.push("Upload model OK", "ok");
            } catch (e) {
              toast.push((e as Error).message, "error");
            }
          }}
        >
          Upload
        </Button>
      </div>
      <HintText>
        File .pt là pickle — chỉ upload file tin cậy. Tối đa 1GB.
      </HintText>
      {upload.isPending && <ProgressBar percent={progress} />}

      {models.error && <ErrorBanner error={models.error} />}
      {models.data?.models?.length === 0 && (
        <EmptyState
          title="Chưa có model"
          hint="Bước tiếp theo: chọn file .pt. Ví dụ: yolo26m.pt hoặc rtdetr-l.pt."
        />
      )}
      {models.data && (models.data.models?.length ?? 0) > 0 && (
        <Table>
          <THead>
            <TR>
              <TH>name</TH>
              <TH>type</TH>
              <TH>MB</TH>
              <TH>sha</TH>
              <TH>uploaded</TH>
            </TR>
          </THead>
          <tbody>
            {models.data.models?.map((m) => (
              <TR key={m.name}>
                <TD className="font-mono">{m.display_name ?? m.name}</TD>
                <TD>{m.type}</TD>
                <TD>{fmt(m.size_mb, 1)}</TD>
                <TD className="font-mono text-[10px]">{shortSha(m.sha256)}</TD>
                <TD>{fmtTime(m.uploaded_at)}</TD>
                <TD>
                  <Button
                    size="sm"
                    variant="danger"
                    onClick={async () => {
                      if (confirm("Xóa model?"))
                        try {
                          await del.mutateAsync(m.name);
                        } catch (e) {
                          toast.push((e as Error).message, "error");
                        }
                    }}
                  >
                    Xóa
                  </Button>
                </TD>
              </TR>
            ))}
          </tbody>
        </Table>
      )}
    </Card>
  );
}

export default function LibraryPage() {
  return (
    <div className="p-4 space-y-4">
      <h1 className="text-xl font-semibold">Library</h1>
      <PageGuide pageId="library" />
      <ErrorBoundary>
        <UploadSection />
        <DetailPanel />
        <ModelSection />
      </ErrorBoundary>
    </div>
  );
}
