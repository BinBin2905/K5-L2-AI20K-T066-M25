// Upload endpoints: list/detail/files/pair/from-path/replace/delete.
import { absoluteUrl, apiUrl, http, parseErrPayload, qs, request } from "./client";
import type {
  FileItem,
  OkResponse,
  UploadCreateResponse,
  UploadDetailResponse,
  UploadFilesResponse,
  UploadListItem,
  UploadPairResponse,
} from "./schema";

export const uploadKeys = {
  all: ["uploads"] as const,
  list: (kind?: string | null, unlinked?: boolean | null) =>
    ["uploads", kind ?? null, unlinked ?? null] as const,
  detail: (id: string) => ["uploads", "detail", id] as const,
  files: (id: string, offset: number, limit: number) =>
    ["uploads", "files", id, offset, limit] as const,
};

export const listUploads = (kind?: string | null, unlinked?: boolean | null) =>
  http.get<UploadListItem[]>(`/uploads${qs({ kind, unlinked })}`);

export const getUpload = (id: string) =>
  http.get<UploadDetailResponse>(`/uploads/${encodeURIComponent(id)}`);

export const listUploadFiles = (id: string, offset = 0, limit = 100) =>
  http.get<UploadFilesResponse>(
    `/uploads/${encodeURIComponent(id)}/files${qs({ offset, limit })}`,
  );

export function uploadFileUrl(uploadId: string, path: string): string {
  return absoluteUrl(
    `/uploads/${encodeURIComponent(uploadId)}/files/${encodeURIComponent(path)}`,
  );
}

// ---- Upload có tiến trình bằng XHR ----
export interface UploadArgs {
  kind: "images" | "gt";
  files: File[];
  name?: string | null;
  linked_upload_id?: string | null;
  ann_format?: string | null;
  gt_geometry?: string | null;
}

function filesUnder(files: File[]): File[] {
  const total = files.reduce((s, f) => s + f.size, 0);
  if (files.length > 5000) throw new Error("Vượt quá 5000 file mỗi upload");
  if (total > 2 * 1024 ** 3) throw new Error("Vượt quá 2GB mỗi upload");
  return files;
}

export type UploadTransfer = {
  eventId: string;
  signal: AbortSignal;
  progress: (loaded: number, total: number) => void;
  processing: () => void;
};

export function xhrSend<T>(
  url: string,
  fd: FormData,
  onProgress?: (pct: number) => void,
  transfer?: UploadTransfer,
): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    if (transfer?.signal.aborted) {
      reject(new DOMException("Đã hủy tải lên", "AbortError"));
      return;
    }
    xhr.open("POST", url);
    if (transfer) xhr.setRequestHeader("X-Event-Id", transfer.eventId);
    const abort = () => xhr.abort();
    transfer?.signal.addEventListener("abort", abort, { once: true });
    xhr.onloadend = () => transfer?.signal.removeEventListener("abort", abort);
    xhr.onabort = () => reject(new DOMException("Đã hủy tải lên", "AbortError"));
    xhr.upload.onload = () => transfer?.processing();
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && e.total > 0) {
        onProgress?.((e.loaded / e.total) * 100);
        transfer?.progress(e.loaded, e.total);
      }
    };
    xhr.onerror = () => reject(new Error("Lỗi mạng khi upload"));
    xhr.onload = () => {
      let data: unknown = xhr.responseText;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        /* noop */
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data as T);
      else reject(parseErrPayload(xhr.status, data));
    };
    xhr.send(fd);
  });
}

export function uploadOne(
  a: UploadArgs,
  onProgress?: (pct: number) => void,
  transfer?: UploadTransfer,
): Promise<UploadCreateResponse> {
  filesUnder(a.files);
  const fd = new FormData();
  fd.append("kind", a.kind);
  if (a.name) fd.append("name", a.name);
  if (a.linked_upload_id) fd.append("linked_upload_id", a.linked_upload_id);
  if (a.ann_format) fd.append("ann_format", a.ann_format);
  if (a.gt_geometry) fd.append("gt_geometry", a.gt_geometry);
  for (const f of a.files) {
    fd.append(
      "files",
      f,
      (f as File & { webkitRelativePath?: string }).webkitRelativePath ||
        f.name,
    );
  }
  return xhrSend<UploadCreateResponse>(apiUrl("/uploads"), fd, onProgress, transfer);
}

export function uploadPair(
  args: {
    images: File[];
    gt: File[];
    name?: string | null;
    ann_format?: string | null;
    gt_geometry?: string | null;
  },
  onProgress?: (pct: number) => void,
  transfer?: UploadTransfer,
): Promise<UploadPairResponse> {
  filesUnder(args.images);
  filesUnder(args.gt);
  const fd = new FormData();
  if (args.name) fd.append("name", args.name);
  if (args.ann_format) fd.append("ann_format", args.ann_format);
  if (args.gt_geometry) fd.append("gt_geometry", args.gt_geometry);
  for (const f of args.images) {
    fd.append(
      "images",
      f,
      (f as File & { webkitRelativePath?: string }).webkitRelativePath ||
        f.name,
    );
  }
  for (const f of args.gt) {
    fd.append(
      "gt",
      f,
      (f as File & { webkitRelativePath?: string }).webkitRelativePath ||
        f.name,
    );
  }
  return xhrSend<UploadPairResponse>(apiUrl("/uploads/pair"), fd, onProgress, transfer);
}

export const uploadFromPath = ({ eventId, ...body }: {
  kind: "images" | "gt";
  path: string;
  name?: string | null;
  linked_upload_id?: string | null;
  ann_format?: string | null;
  gt_geometry?: string | null;
  eventId?: string;
}) => request<UploadCreateResponse>("POST", "/uploads/from-path", body, {
  headers: eventId ? { "X-Event-Id": eventId } : undefined,
});

export const replaceUpload = async (
  id: string,
  files: File[],
  ann_format?: string | null,
  gt_geometry?: string | null,
): Promise<UploadCreateResponse> => {
  filesUnder(files);
  const fd = new FormData();
  if (ann_format) fd.append("ann_format", ann_format);
  if (gt_geometry) fd.append("gt_geometry", gt_geometry);
  for (const f of files) {
    fd.append(
      "files",
      f,
      (f as File & { webkitRelativePath?: string }).webkitRelativePath ||
        f.name,
    );
  }
  const res = await fetch(apiUrl(`/uploads/${encodeURIComponent(id)}`), {
    method: "PUT",
    body: fd,
  });
  if (!res.ok) {
    const t = await res.text();
    let d: unknown = t;
    try {
      d = JSON.parse(t);
    } catch {
      /* noop */
    }
    throw d;
  }
  return (await res.json()) as UploadCreateResponse;
};

export const deleteUpload = (id: string, cascade = true) =>
  http.del<OkResponse>(`/uploads/${encodeURIComponent(id)}${qs({ cascade })}`);

export async function fetchUploadFileText(
  uploadId: string,
  path: string,
): Promise<string | null> {
  const url = apiUrl(
    `/uploads/${encodeURIComponent(uploadId)}/files/${encodeURIComponent(path)}`,
  );
  const res = await fetch(url);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.text();
}

export type { FileItem };
