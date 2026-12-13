import { Link, useSearchParams } from "react-router-dom";
import { DockerImages } from "./DockerImages";
import { Tabs } from "../components/ui/Tabs";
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
  useUploadDetail,
} from "../hooks/useQueries";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Modal } from "../components/ui/Modal";
import { UploadForm } from "../components/ui/UploadForm";
import { useToast } from "../components/ui/Toast";
import { Table, THead, TH, TR, TD } from "../components/ui/Table";
import { fmtTime, shortSha, fmt, fmtInt } from "../lib/format";
import { uploadFileUrl } from "../api/uploads";
import { newEventId } from "../api/events";
import { ErrorBoundary } from "../components/ui/ErrorBoundary";
import { MetricLabel } from "../components/ui/MetricLabel"; // <-- Đã sửa đường dẫn import
import { PageHeader } from "../components/ui/PageHeader";
import { Icon } from "../components/ui/Icon";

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

function UploadSection({ inspect }: { inspect: (id: string) => void }) {
  const toast = useToast();
  const images = useUploads("images", null);
  const gt = useUploads("gt", null);
  const [withGt, setWithGt] = useState(false);
  const [kind, setKind] = useState<"images" | "gt">("images");
  const [annFormat, setAnnFormat] = useState("yolo");
  const [linkedImagesId, setLinkedImagesId] = useState("");
  const [geometry, setGeometry] = useState<Record<string, boolean>>({
    rectangle: true,
    polygon: false,
    line: false,
  });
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

  return (
    <Card
      title="Bộ ảnh và nhãn"
      icon="upload"
      right={
        <div className="flex items-center gap-1.5">
          <Badge tone="muted">
            <Icon name="image" size={12} />
            {images.data?.length ?? 0} bộ ảnh
          </Badge>
          <Badge tone="muted">
            <Icon name="file" size={12} />
            {gt.data?.length ?? 0} bộ GT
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
          <label hidden={withGt}>
            <span className="form-label">Loại</span>
            <select
              value={kind}
              onChange={(e) => setKind(e.target.value as "images" | "gt")}
              className="field"
            >
              <option value="images">Ảnh</option>
              <option value="gt">Nhãn chuẩn</option>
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

        <UploadForm
          key={withGt ? "pair" : kind}
          pickers={withGt ? [
            { label: "Ảnh ZIP", accept: ".zip", limit: 2 },
            { label: "GT ZIP", accept: ".zip", limit: 2 },
          ] : [{
            label: kind === "images" ? "Ảnh" : "GT",
            accept: kind === "images" ? ".zip,.jpg,.jpeg,.png,.bmp,.tif,.tiff,.webp" : ".zip,.json,.txt,.xml",
            multiple: true, folders: true, limit: 2,
          }]}
          reason={!withGt && kind === "gt" && !linkedImagesId ? "Chọn bộ ảnh để liên kết GT." : undefined}
          send={async ([files, gtFiles], transfer) => {
            const options = { ann_format: annFormat, gt_geometry: geometryStr };
            if (withGt) {
              const result = await pair.mutateAsync({ images: files, gt: gtFiles, ...options, transfer });
              return `Ảnh ${result.images.upload_id} · ${result.images.num_files} file. GT ${result.gt.upload_id} · ${result.gt.num_files} file. ${result.gt.notice ?? ""}`;
            }
            const result = await single.mutateAsync({ kind, files, ...options, transfer,
              linked_upload_id: kind === "gt" ? linkedImagesId : undefined });
            return `${result.upload_id} · ${result.num_files} file. ${result.notice ?? ""}`;
          }}
        />

        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setPathModal(true)}>
            <Icon name="folder" size={14} />
            Nhập từ đường dẫn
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
              title="Chưa có bộ ảnh"
              hint="Bước tiếp theo: tải ảnh .zip. Ví dụ: bdd_val_200.zip."
            />
          )}
          {images.data && images.data.length > 0 && (
            <Table>
              <THead>
                <TR>
                  <TH>id</TH>
                  <TH>Nhãn chuẩn</TH>
                  <TH className="text-right">Số tệp</TH>
                  <TH className="text-right">MB</TH>
                  <TH>Phiên bản</TH>
                  <TH>hash</TH>
                  <TH className="w-px" />
                </TR>
              </THead>
              <tbody>
                {images.data.map((u) => (
                  <TR key={u.upload_id}>
                    <TD><button className="action font-mono" onClick={() => inspect(u.upload_id)}>{u.upload_id}</button></TD>
                    <TD>
                      <Badge tone="muted">{u.linked_upload_id || "Chưa liên kết"}</Badge>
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
          <SubHeading count={gt.data?.length}>Nhãn chuẩn</SubHeading>
          {gt.data && gt.data.length === 0 && (
            <EmptyState
              icon="file"
              title="Chưa có nhãn chuẩn"
              hint="Bước tiếp theo: tải file GT (.zip). Ví dụ: bdd_val_200_gt.zip."
            />
          )}
          {gt.data && gt.data.length > 0 && (
            <Table>
              <THead>
                <TR>
                  <TH>id</TH>
                  <TH>Định dạng</TH>
                  <TH className="text-right">Số tệp</TH>
                  <TH>Chuyển đổi</TH>
                  <TH className="w-px" />
                </TR>
              </THead>
              <tbody>
                {gt.data.map((u) => (
                  <TR key={u.upload_id}>
                    <TD><button className="action font-mono" onClick={() => inspect(u.upload_id)}>{u.upload_id}</button></TD>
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
        title="Nhập từ đường dẫn"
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
                if (kind === "gt" && !linkedImagesId) {
                  toast.push("Chọn bộ ảnh đã upload để liên kết GT", "error");
                  return;
                }
                const eventId = newEventId();
                const id = `upload:${eventId}`;
                toast.report(id, "Đang nhập dữ liệu từ đường dẫn.", "running");
                try {
                  await fromPath.mutateAsync({ kind, path, eventId, linked_upload_id: kind === "gt" ? linkedImagesId : undefined, ann_format: kind === "gt" ? annFormat : undefined, gt_geometry: kind === "gt" ? geometryStr : undefined });
                  toast.report(id, "Đã nhập dữ liệu.", "done");
                  if (kind === "gt") setLinkedImagesId("");
                  setPathModal(false);
                } catch (e) {
                  toast.report(id, (e as Error).message ?? "Lỗi import", "failed");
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

function DetailPanel({ id, setId }: { id: string | null; setId: (id: string | null) => void }) {
  const [page, setPage] = useState({id, offset: 0});
  const offset = page.id === id ? page.offset : 0;
  const setOffset = (offset: number) => setPage({ id, offset });
  const limit = 50;
  const detail = useUploadDetail(id);
  const files = useUploadFiles(id, offset, limit);
  return (
    <Card
      title="Chi tiết dữ liệu"
      icon="search"
      subtitle="Chọn ID trong bảng hoặc nhập ID để xem danh sách tệp."
      right={
        <div className="relative">
          <Icon
            name="search"
            size={14}
            className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-muted"
          />
          <input
            className="field w-56 !pl-8 font-mono text-xs"
            placeholder="ID dữ liệu" value={id ?? ""}
            onChange={(e) => { setOffset(0); setId(e.target.value.trim() || null); }}
          />
        </div>
      }
    >
      {!id ? (
        <EmptyState icon="search" title="Chưa chọn dữ liệu" />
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
                    <TH>Tên</TH>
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
  const [displayName, setDisplayName] = useState("");

  return (
    <Card
      title="Mô hình"
      icon="model"
      subtitle="Model, dự đoán đã có và API do quản trị viên kết nối"
      right={<Badge tone="muted">{models.data?.models?.length ?? 0} mô hình</Badge>}
    >
      <div className="space-y-5">
        <label className="block max-w-sm">
          <span className="form-label"><MetricLabel k="display_name" name="Tên hiển thị" /></span>
          <input className="w-full field" value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
        </label>
        <UploadForm pickers={[{ label: "Model (.pt, .onnx) hoặc dự đoán (.zip)", accept: ".pt,.onnx,.zip", limit: 1 }]}
          send={async ([[file]], transfer) => {
            const result = await upload.mutateAsync({ file, displayName: displayName || null, transfer });
            return `${result.name} · 1 file`;
          }} />
        <p className="text-xs text-warn">Chỉ tải mô hình từ nguồn tin cậy.</p>
        <details className="space-y-2 text-sm text-fg-dim">
          <summary className="cursor-pointer text-accent">Cách đóng gói dự đoán và kết nối API</summary>
          <p>ZIP tối đa 32 MiB. Đặt file ở gốc ZIP và giữ tên, thư mục con tương ứng với từng ảnh.</p>
          <p>YOLO · classes.txt và mỗi ảnh một file .txt gồm class_id cx cy w h confidence, tọa độ chuẩn hóa. Để trống file nếu không có box.</p>
          <p>COCO · instances.json chứa images, categories và results.json chứa danh sách dự đoán.</p>
          <p>M25 · predictions.json dùng tọa độ pixel x1, y1, x2, y2, điểm và ID lớp.</p>
          <code className="block break-all">{'{"classes":["car"],"predictions":{"a.jpg":[[10,20,90,80,0.95,0]]}}'}</code>
          <p>API · Quản trị viên đặt file tên.api chứa URL dịch vụ trong workspace/models. Chọn dịch vụ ở Benchmark để xác nhận gửi ảnh.</p>
        </details>

        {models.error && <ErrorBanner error={models.error} />}
        {models.isLoading && <div className="skeleton h-24" />}
        {models.data?.models?.length === 0 && (
          <EmptyState
            icon="model"
            title="Chưa có model"
            hint="Tải model hoặc ZIP dự đoán để bắt đầu benchmark."
          />
        )}
        {models.data && (models.data.models?.length ?? 0) > 0 && (
          <Table>
            <THead>
              <TR>
                <TH>Tên</TH>
                <TH>Loại</TH>
                <TH className="text-right">MB</TH>
                <TH>sha</TH>
                <TH>Ngày tải</TH>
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
                    {m.type === "external" ? "Quản lý riêng" : <Button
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
                    </Button>}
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
  const [params, setParams] = useSearchParams();
  const [id, setId] = useState<string | null>(null);
  const tab = params.get("tab") === "docker" ? "docker" : params.get("tab") === "models" ? "models" : "images";
  return (
    <div className="page">
      <PageHeader title="Thư viện" right={<Link className="primary-link" to="/benchmark?new=1"><Icon name="play" size={14}/>Benchmark mới</Link>} />
      <Tabs label="Loại dữ liệu" value={tab} select={tab => setParams({ tab })} items={[
        { id: "images", label: <span className="flex items-center gap-2"><Icon name="image" size={16}/>Ảnh và nhãn</span> },
        { id: "models", label: <span className="flex items-center gap-2"><Icon name="model" size={16}/>Mô hình</span> },
        { id: "docker", label: "Docker Images" },
      ]}>
        {tab === "docker" && <ErrorBoundary><DockerImages /></ErrorBoundary>}
        <div hidden={tab !== "images"} className="space-y-5">
          <ErrorBoundary>
            <UploadSection inspect={value => {
              setId(value);
              requestAnimationFrame(() => document.getElementById("upload-detail")?.scrollIntoView({block: "start"}));
            }} />
            <div id="upload-detail"><DetailPanel id={id} setId={setId} /></div>
          </ErrorBoundary>
        </div>
        <div hidden={tab !== "models"}>
          <ErrorBoundary><ModelSection /></ErrorBoundary>
        </div>
      </Tabs>
    </div>
  );
}
