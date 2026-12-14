import { http } from "../api/client";
import type { UploadTransfer } from "../api/uploads";
// Hook bọc TanStack Query cho từng resource.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getHealth, healthKeys } from "../api/health";
import { deleteModel, listModels, modelKeys, uploadModel } from "../api/models";
import {
  deleteUpload,
  getUpload,
  listUploadFiles,
  listUploads,
  uploadFileUrl,
  uploadFromPath,
  uploadOne,
  uploadPair,
  uploadKeys,
} from "../api/uploads";
import {
  cancelJob,
  createJobs,
  deleteJob,
  getJobResult,
  jobKeys,
  listJobs,
  patchJob,
} from "../api/jobs";
import {
  compareGroup,
  compareJobIds,
  compareKeys,
  compareSeries,
} from "../api/compare";
import {
  createSeries,
  deleteSeries,
  getSeries,
  listSeries,
  patchSeries,
  seriesKeys,
} from "../api/series";
import type { JobPatchRequest, SeriesPatchRequest } from "../api/schema";

export function useHealth() {
  return useQuery({
    queryKey: healthKeys.root,
    queryFn: getHealth,
    refetchInterval: 15000,
    refetchOnWindowFocus: true,
    retry: 0,
  });
}

export function useImageAvailability() {
  return useQuery({
    queryKey: ["image-manager-mode"],
    queryFn: () => http.get<{demo?: boolean; mode: "docker" | "simulation" | "disabled"}>("/image-submissions/availability"),
  });
}

export function useDemoMode() {
  const availability = useImageAvailability();
  const access = useQuery({
    queryKey: ["model-access"],
    queryFn: () => http.get<{demo: boolean}>("/models/access"),
    enabled: availability.isError,
  });
  return (availability.isError ? access.data : availability.data)?.demo === true;
}

export function useModels() {
  return useQuery({ queryKey: modelKeys.root, queryFn: listModels });
}

export function useUploadModel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: {
      file: File;
      displayName: string | null;
      onProgress?: (p: number) => void;
      transfer?: UploadTransfer;
    }) => uploadModel(a.file, a.displayName, a.onProgress, a.transfer),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: modelKeys.root }); },
  });
}

export function useDeleteModel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => deleteModel(name),
    onSuccess: () => qc.invalidateQueries({ queryKey: modelKeys.root }),
  });
}

export function useUploads(kind?: string | null, unlinked?: boolean | null) {
  return useQuery({
    queryKey: uploadKeys.list(kind, unlinked),
    queryFn: () => listUploads(kind, unlinked),
  });
}

export function useUploadDetail(id: string | null) {
  return useQuery({
    queryKey: uploadKeys.detail(id ?? ""),
    queryFn: () => getUpload(id as string),
    enabled: Boolean(id),
  });
}

export function useUploadFiles(
  id: string | null,
  offset: number,
  limit: number,
) {
  return useQuery({
    queryKey: uploadKeys.files(id ?? "", offset, limit),
    queryFn: () => listUploadFiles(id as string, offset, limit),
    enabled: Boolean(id),
  });
}

export function useDeleteUpload() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: { id: string; cascade?: boolean }) =>
      deleteUpload(a.id, a.cascade ?? true),
    onSuccess: () => qc.invalidateQueries({ queryKey: uploadKeys.all }),
  });
}

export function useUploadFile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: Parameters<typeof uploadOne>[0] & { transfer?: UploadTransfer }) => uploadOne(a, undefined, a.transfer),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: uploadKeys.all }); },
  });
}

export function useUploadPair() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: Parameters<typeof uploadPair>[0] & { transfer?: UploadTransfer }) => uploadPair(a, undefined, a.transfer),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: uploadKeys.all }); },
  });
}

export function useUploadFromPath() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: uploadFromPath,
    onSuccess: () => qc.invalidateQueries({ queryKey: uploadKeys.all }),
  });
}

export function useJobs(filters: {
  series_id?: string | null;
  group_id?: string | null;
  status?: string | null;
  model?: string | null;
  images_upload_id?: string | null;
  gt_upload_id?: string | null;
  offset?: number;
  limit?: number;
}, enabled = true) {
  return useQuery({
    queryKey: jobKeys.list(filters),
    queryFn: () => listJobs(filters),
    enabled,
    refetchInterval: 5000,
  });
}

export function useCreateJobs(key?: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Parameters<typeof createJobs>[0]) => createJobs(body, key),
    onSuccess: () => qc.invalidateQueries({ queryKey: jobKeys.all }),
  });
}

export function useJobResult(jobId: string | null) {
  return useQuery({
    queryKey: jobKeys.result(jobId ?? ""),
    queryFn: () => getJobResult(jobId as string),
    enabled: Boolean(jobId),
  });
}

export function useCancelJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => cancelJob(id),
    onSuccess: (_d, id) =>
      qc.invalidateQueries({ queryKey: jobKeys.detail(id) }),
  });
}

export function usePatchJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: { id: string; body: JobPatchRequest }) =>
      patchJob(a.id, a.body),
    onSuccess: () => qc.invalidateQueries({ queryKey: jobKeys.all }),
  });
}

export function useDeleteJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteJob(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: jobKeys.all }),
  });
}

export function useCompareGroup(groupId: string | null) {
  return useQuery({
    queryKey: compareKeys.group(groupId ?? ""),
    queryFn: () => compareGroup(groupId as string),
    enabled: Boolean(groupId),
  });
}

export function useCompareJobIds(ids: string[]) {
  return useQuery({
    queryKey: compareKeys.jobIds(ids),
    queryFn: () => compareJobIds(ids),
    enabled: ids.length >= 2,
  });
}

export function useCompareSeries(
  id: string | null,
  baseline: "first" | "previous",
  rounds?: string,
) {
  return useQuery({
    queryKey: compareKeys.series(id ?? "", baseline, rounds ?? ""),
    queryFn: () => compareSeries(id as string, baseline, rounds),
    enabled: Boolean(id),
    refetchInterval: ({ state }) => state.data?.rounds.some((round) =>
      round.status === "queued" || round.status === "running") ? 3000 : false,
  });
}

export function useSeriesList(offset: number, limit: number) {
  return useQuery({
    queryKey: seriesKeys.list(offset, limit),
    queryFn: () => listSeries(offset, limit),
  });
}

export function useSeriesDetail(id: string | null) {
  return useQuery({
    queryKey: seriesKeys.detail(id ?? ""),
    queryFn: () => getSeries(id as string),
    enabled: Boolean(id),
  });
}

export function useCreateSeries() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createSeries,
    onSuccess: () => qc.invalidateQueries({ queryKey: seriesKeys.all }),
  });
}

export function usePatchSeries() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: { id: string; body: SeriesPatchRequest }) =>
      patchSeries(a.id, a.body),
    onSuccess: () => qc.invalidateQueries({ queryKey: seriesKeys.all }),
  });
}

export function useDeleteSeries() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (a: { id: string; deleteJobs: boolean }) =>
      deleteSeries(a.id, a.deleteJobs),
    onSuccess: () => qc.invalidateQueries({ queryKey: seriesKeys.all }),
  });
}

export { uploadFileUrl };
