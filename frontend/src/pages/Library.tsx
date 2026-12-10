// Library: uploads + models.
import { useMemo, useState, type ReactNode } from "react";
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
import { MetricLabel } from "../components/ui/MetricLabel"; // <-- Đã sửa đường dẫn import
import { PageHeader } from "../components/ui/PageHeader";
import { Icon } from "../components/ui/Icon";

// Chỉ báo "đang tải lên" khi chưa có số % thật.
function BusyIndicator({ progress }: { progress: number }) {
  if (progress > 0) return <ProgressBar percent={progress} />;
  return (
    <div className="flex items-center gap-2.5 rounded-lg border border-accent/20 bg-accent/[0.04] px-3 py-2.5 text-xs text-fg-dim animate-fade-in">
      <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-accent/25 border-t-accent" />
      Đang tải lên và xử lý…
    </div>
  );
}

function SubHeading({
  children,
  count,
}: {
  children: ReactNode;
  count?: number;
}) {
  return (
    <div className="mb-2.5 flex items-center gap-2">
      <span className="eyebrow !text-fg-dim">{children}</span>
      {count !== undefined && (
        <span className="font-mono text-[11px] text-muted">{count}</span>
      )}
      <span className="h-px flex-1 bg-border" />
    </div>
  );
}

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
      icon="upload"
      tone="accent"
      subtitle="Bộ ảnh và nhãn ground-truth (ưu tiên .zip)"
      right={
        <div className="flex items-center gap-1.5">
          <Badge tone="muted">
            <Icon name="image" size={12} />
            {images.data?.length ?? 0} images
          </Badge>
          <Badge tone="muted">
            <Icon name="file" size={12} />
            {gt.data?.length ?? 0} gt
          </Badge>
        </div>
      }
    >
      <div className="space-y-5">
        {/* Thanh tuỳ chọn */}
        <div className="flex flex-wrap items-end gap-x-5 gap-y-3 rounded-lg border border-border bg-surface-2/30 p-3">
          <label className="group flex h-[34px] cursor-pointer select-none items-center gap-2.5">
            <input
              type="checkbox"
              className="peer sr-only"
              checked={withGt}
              onChange={(e) => setWithGt(e.target.checked)}
            />
            <span className="relative h-5 w-9 rounded-full border border-border-strong bg-surface-3 transition-colors peer-checked:border-accent/60 peer-checked:bg-accent/80 peer-focus-visible:shadow-glow">
              <span className="absolute left-0.5 top-0.5 h-3.5 w-3.5 rounded-full bg-fg-dim shadow transition-transform duration-200 ease-out-expo group-has-[:checked]:translate-x-4 group-has-[:checked]:bg-accent-fg" />
            </span>
            <span className="text-[13px] font-medium text-fg-dim">
              <MetricLabel k="btn_kem_gt" name="Kèm GT" />
            </span>
          </label>
          <span className="hidden h-[34px] w-px bg-border sm:block" />
          <label className="block">
            <span className="form-label">Loại</span>
            <select
              value={kind}
              onChange={(e) => setKind(e.target.value as "images" | "gt")}
              className="field"
            >
              <option value="images">images</option>
              <option value="gt">gt</option>
            </select>
          </label>
          {(kind === "gt" || withGt) && (
            <label className="block animate-fade-in">
              <span className="form-label">
                <MetricLabel k="ann_format" />
              </span>
              <select
                value={annFormat}
                onChange={(e) => setAnnFormat(e.target.value)}
                className="field"
              >
                {["yolo", "coco", "voc", "supervisely", "datasetninja"].map(
                  (f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ),
                )}
              </select>
            </label>
          )}
          {kind === "gt" && !withGt && (
            <label className="block animate-fade-in">
              <span className="form-label">Images đã upload</span>
              <select value={linkedImagesId} onChange={(e) => setLinkedImagesId(e.target.value)} className="block field min-w-[220px]">
                <option value="">— chọn images —</option>
                {images.data?.filter((u) => !u.linked_upload_id).map((u) => (
                  <option key={u.upload_id} value={u.upload_id}>{u.name || u.upload_id} · {u.num_files} ảnh</option>
                ))}
              </select>
            </label>
          )}
          {(kind === "gt" || withGt) &&
            (annFormat === "supervisely" || annFormat === "datasetninja") && (
              <div className="animate-fade-in">
                <span className="form-label">
                  <MetricLabel k="gt_geometry" />
                </span>
                <div className="flex h-[34px] items-center gap-1">
                  {(["rectangle", "polygon", "line"] as const).map((g) => (
                    <label
                      key={g}
                      className={`flex h-full cursor-pointer items-center gap-1.5 rounded-md border px-2.5 text-xs transition-colors ${
                        geometry[g]
                          ? "border-accent/40 bg-accent/[0.07] text-fg"
                          : "border-border text-muted hover:border-border-strong"
                      }`}
                    >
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
              </div>
            )}
        </div>

        {/* Vùng chọn file */}
        {withGt ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <label className={`dropzone ${pairImages ? "!border-ok/40 !bg-ok/[0.03]" : ""}`}>
              <span className="flex items-center gap-2 text-[13px] font-medium text-fg-dim">
                <span className="grid h-6 w-6 place-items-center rounded-md bg-surface-3 font-mono text-[11px] text-fg">1</span>
                Images ZIP
                {pairImages && (
                  <Badge tone="ok" dot>
                    {pairImages.name}
                  </Badge>
                )}
              </span>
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
            <label className={`dropzone ${!pairImages ? "opacity-60" : ""}`}>
              <span className="flex items-center gap-2 text-[13px] font-medium text-fg-dim">
                <span className="grid h-6 w-6 place-items-center rounded-md bg-surface-3 font-mono text-[11px] text-fg">2</span>
                GT ZIP
                <span className="text-[11px] font-normal text-muted">
                  — tải lên ngay khi chọn
                </span>
              </span>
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
          <label className="dropzone">
            <span className="flex items-center gap-3">
              <span className="grid h-9 w-9 place-items-center rounded-lg border border-border-strong bg-surface-3 text-accent">
                <Icon name="archive" size={18} />
              </span>
              <span>
                <span className="block text-[13px] font-medium text-fg">
                  Chọn file/folder
                </span>
                <span className="block text-xs text-muted">
                  Ưu tiên .zip · loại hiện tại:{" "}
                  <span className="font-mono text-fg-dim">{kind}</span>
                </span>
              </span>
            </span>
            <input
              type="file"
              multiple
              onChange={(e) => handleFiles(e.target.files)}
              disabled={busy}
            />
          </label>
        )}

        {busy && <BusyIndicator progress={progress} />}

        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setPathModal(true)}>
            <Icon name="folder" size={14} />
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
            <Icon
              name="refresh"
              size={14}
              className={images.isFetching || gt.isFetching ? "animate-spin" : ""}
            />
            Làm mới
          </Button>
        </div>

        {images.error && <ErrorBanner error={images.error} />}

        <div>
          <SubHeading count={images.data?.length}>Bộ ảnh</SubHeading>
          {images.isLoading && <div className="skeleton h-24" />}
          {images.data && images.data.length === 0 && (
            <EmptyState
              icon="image"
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
                  <TH className="text-right">files</TH>
                  <TH className="text-right">MB</TH>
                  <TH>rev</TH>
                  <TH>hash</TH>
                  <TH className="w-px" />
                </TR>
              </THead>
              <tbody>
                {images.data.map((u) => (
                  <TR key={u.upload_id}>
                    <TD className="font-mono !text-fg">{u.upload_id}</TD>
                    <TD>
                      <Badge tone="muted">{u.kind}</Badge>
                    </TD>
                    <TD className="text-right font-mono">{fmtInt(u.num_files)}</TD>
                    <TD className="text-right font-mono">{fmt(u.total_mb, 1)}</TD>
                    <TD className="font-mono">{u.revision}</TD>
                    <TD className="font-mono text-[11px] text-muted">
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
        </div>

        <div>
          <SubHeading count={gt.data?.length}>GT uploads</SubHeading>
          {gt.data && gt.data.length === 0 && (
            <EmptyState
              icon="file"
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
                  <TH className="text-right">files</TH>
                  <TH>conv</TH>
                  <TH className="w-px" />
                </TR>
              </THead>
              <tbody>
                {gt.data.map((u) => (
                  <TR key={u.upload_id}>
                    <TD className="font-mono !text-fg">{u.upload_id}</TD>
                    <TD>
                      {u.ann_format ? <Badge tone="muted">{u.ann_format}</Badge> : "–"}
                    </TD>
                    <TD className="text-right font-mono">{fmtInt(u.num_files)}</TD>
                    <TD>
                      {u.converted ? (
                        <span className="inline-flex items-center gap-1 text-ok">
                          <Icon name="check" size={13} strokeWidth={2.4} />
                          yolo
                        </span>
                      ) : (
                        <span className="text-muted">–</span>
                      )}
                    </TD>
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
        <div className="space-y-4">
          <label className="block">
            <span className="form-label">
              Đường dẫn trên máy chủ
              <span className="font-normal text-muted">
                · loại <span className="font-mono">{kind}</span>
              </span>
            </span>
            <input
              className="w-full field font-mono"
              value={path}
              onChange={(e) => setPath(e.target.value)}
              placeholder="/path/to/folder"
              autoFocus
            />
          </label>
          <div className="flex justify-end gap-2 border-t border-border pt-4">
            <Button onClick={() => setPathModal(false)}>
              Hủy
            </Button>
            <Button
              variant="primary"
              disabled={fromPath.isPending}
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
              <Icon name="download" size={14} />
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
      variant="ghost"
      className="!px-2 text-muted hover:!bg-danger/10 hover:!text-danger"
      title="Xóa upload"
      aria-label={`Xóa upload ${id}`}
      disabled={del.isPending}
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
      <Icon name="trash" size={14} />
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
      icon="search"
      tone="accent-2"
      subtitle="Tra cứu metadata và danh sách file theo upload_id"
      right={
        <div className="relative">
          <Icon
            name="search"
            size={14}
            className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-muted"
          />
          <input
            className="field w-56 !pl-8 font-mono text-xs"
            placeholder="upload_id"
            onChange={(e) => setId(e.target.value.trim() || null)}
          />
        </div>
      }
    >
      {!id ? (
        <EmptyState icon="search" title="Nhập upload_id để xem chi tiết" />
      ) : detail.error ? (
        <ErrorBanner error={detail.error} />
      ) : detail.isLoading ? (
        <div className="skeleton h-32" />
      ) : (
        detail.data && (
          <div className="space-y-4 animate-fade-in">
            <dl className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {[
                { k: "id", v: <span className="font-mono">{detail.data.upload_id}</span> },
                { k: "kind", v: detail.data.kind },
                { k: <MetricLabel k="revision" />, v: <span className="font-mono">{detail.data.revision}</span> },
                { k: <MetricLabel k="content_hash" />, v: <span className="font-mono">{shortSha(detail.data.content_hash)}</span> },
                { k: "classes", v: (detail.data.classes ?? []).join(", ") || "–" },
                { k: "sample", v: <span className="font-mono text-[11.5px]">{(detail.data.sample_files ?? []).slice(0, 3).join(", ")}</span> },
              ].map((row, i) => (
                <div key={i} className="rounded-lg border border-border bg-surface-2/40 px-3.5 py-2.5">
                  <dt className="eyebrow mb-0.5 normal-case tracking-normal">{row.k}</dt>
                  <dd className="break-words text-[13px] text-fg">{row.v}</dd>
                </div>
              ))}
            </dl>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                onClick={() => setOffset(Math.max(0, offset - limit))}
                disabled={offset === 0}
                aria-label="Trang trước"
              >
                <Icon name="chevron-left" size={14} />
              </Button>
              <span className="font-mono text-xs text-muted">
                <span className="text-fg-dim">{offset + 1}–{offset + (files.data?.items?.length ?? 0)}</span> /{" "}
                {files.data?.total ?? "?"}
              </span>
              <Button
                size="sm"
                onClick={() => setOffset(offset + limit)}
                disabled={(files.data?.total ?? 0) <= offset + limit}
                aria-label="Trang sau"
              >
                <Icon name="chevron-right" size={14} />
              </Button>
            </div>
            {files.data && (
              <Table className="max-h-[420px]">
                <THead>
                  <TR>
                    <TH>name</TH>
                    <TH className="text-right">KB</TH>
                    <TH className="w-px">link</TH>
                  </TR>
                </THead>
                <tbody>
                  {files.data.items?.map((f) => (
                    <TR key={f.name}>
                      <TD className="font-mono !text-fg">{f.name}</TD>
                      <TD className="text-right font-mono">{fmt(f.size_kb, 1)}</TD>
                      <TD>
                        <a
                          className="link inline-flex items-center gap-1 whitespace-nowrap text-xs"
                          href={uploadFileUrl(detail.data!.upload_id, f.name)}
                          target="_blank"
                          rel="noreferrer"
                        >
                          mở
                          <Icon name="link" size={12} />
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
      icon="model"
      tone="accent-3"
      subtitle="Trọng số .pt dùng để chạy benchmark"
      right={<Badge tone="muted">{models.data?.models?.length ?? 0} model</Badge>}
    >
      <div className="space-y-5">
        <div className="grid items-end gap-3 rounded-lg border border-border bg-surface-2/30 p-3 md:grid-cols-[minmax(0,1fr)_minmax(0,240px)_auto]">
          <label className="block">
            <span className="form-label">File .pt</span>
            <input
              type="file"
              accept=".pt"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="h-[34px] w-full"
            />
          </label>
          <label className="block">
            <span className="form-label">
              <MetricLabel k="display_name" />
            </span>
            <input
              className="w-full field"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
            />
          </label>
          <Button
            variant="primary"
            className="h-[34px]"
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
            <Icon name="upload" size={14} />
            Upload
          </Button>
          <div className="flex items-center gap-1.5 text-[11.5px] text-warn md:col-span-3">
            <Icon name="alert" size={13} />
            File .pt là pickle — chỉ upload file tin cậy. Tối đa 1GB.
          </div>
        </div>
        {upload.isPending && <ProgressBar percent={progress} label="Đang upload model" />}

        {models.error && <ErrorBanner error={models.error} />}
        {models.isLoading && <div className="skeleton h-24" />}
        {models.data?.models?.length === 0 && (
          <EmptyState
            icon="model"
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
                <TH className="text-right">MB</TH>
                <TH>sha</TH>
                <TH>uploaded</TH>
                <TH className="w-px" />
              </TR>
            </THead>
            <tbody>
              {models.data.models?.map((m) => (
                <TR key={m.name}>
                  <TD className="font-mono !text-fg">{m.display_name ?? m.name}</TD>
                  <TD>
                    <Badge tone="muted">{m.type}</Badge>
                  </TD>
                  <TD className="text-right font-mono">{fmt(m.size_mb, 1)}</TD>
                  <TD className="font-mono text-[11px] text-muted">{shortSha(m.sha256)}</TD>
                  <TD className="whitespace-nowrap">{fmtTime(m.uploaded_at)}</TD>
                  <TD>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="!px-2 text-muted hover:!bg-danger/10 hover:!text-danger"
                      title="Xóa model"
                      aria-label={`Xóa model ${m.name}`}
                      onClick={async () => {
                        if (confirm("Xóa model?"))
                          try {
                            await del.mutateAsync(m.name);
                          } catch (e) {
                            toast.push((e as Error).message, "error");
                          }
                      }}
                    >
                      <Icon name="trash" size={14} />
                    </Button>
                  </TD>
                </TR>
              ))}
            </tbody>
          </Table>
        )}
      </div>
    </Card>
  );
}

export default function LibraryPage() {
  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        step="Bước 01 · Dữ liệu"
        icon="library"
        title="Library"
        description="Quản lý bộ ảnh, nhãn ground-truth và trọng số model — nguồn dữ liệu cho mọi lượt benchmark."
      />
      <div className="stagger space-y-5">
        <PageGuide pageId="library" />
        <ErrorBoundary>
          <div className="space-y-5">
            <UploadSection />
            <DetailPanel />
            <ModelSection />
          </div>
        </ErrorBoundary>
      </div>
    </div>
  );
}
