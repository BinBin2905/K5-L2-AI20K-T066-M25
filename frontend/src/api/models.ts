// Model endpoints: list/upload/delete.
import { apiUrl, http } from "./client";
import { xhrSend, type UploadTransfer } from "./uploads";
import type { ModelItem, ModelListResponse, OkResponse } from "./schema";

export const modelKeys = { root: ["models"] as const };
export const isManagedModel = (name: string) => /^managed-[a-f0-9]{16}\.api$/.test(name);

export const listModels = () => http.get<ModelListResponse>("/models");

export async function uploadModel(
  file: File,
  displayName: string | null,
  onProgress?: (pct: number) => void,
  transfer?: UploadTransfer,
): Promise<ModelItem> {
  const fd = new FormData();
  fd.append("file", file, file.name);
  if (displayName) fd.append("display_name", displayName);
  return xhrSend<ModelItem>(apiUrl("/models"), fd, onProgress, transfer);
}

export const deleteModel = (name: string) =>
  http.del<OkResponse>(`/models/${encodeURIComponent(name)}`);
