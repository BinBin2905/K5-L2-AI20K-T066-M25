// Model endpoints: list/upload/delete.
import { apiUrl, http } from "./client";
import type { ModelItem, ModelListResponse, OkResponse } from "./schema";

export const modelKeys = { root: ["models"] as const };

export const listModels = () => http.get<ModelListResponse>("/models");

export async function uploadModel(
  file: File,
  displayName: string | null,
  onProgress?: (pct: number) => void,
): Promise<ModelItem> {
  const fd = new FormData();
  fd.append("file", file, file.name);
  if (displayName) fd.append("display_name", displayName);
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", apiUrl("/models"));
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress)
        onProgress((e.loaded / e.total) * 100);
    };
    xhr.onerror = () => reject(new Error("Lỗi mạng khi upload model"));
    xhr.onload = () => {
      let data: unknown = xhr.responseText;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        /* noop */
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data as ModelItem);
      else reject(data ?? new Error(`HTTP ${xhr.status}`));
    };
    xhr.send(fd);
  });
}

export const deleteModel = (name: string) =>
  http.del<OkResponse>(`/models/${encodeURIComponent(name)}`);
