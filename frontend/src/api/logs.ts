import { http, qs } from "./client";

export const logLevels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] as const;
type LogLevel = (typeof logLevels)[number];
export type LogFilters = { file: string; level: string; source: string; q: string; offset: number; limit: number };
type LogFile = { name: string; size: number };
type LogEntry = { time: string; level: LogLevel; source: string; message: string };
type LogPage = { entries: LogEntry[]; sources: string[]; total: number; truncated: boolean };

export const listLogFiles = (signal?: AbortSignal) => http.get<LogFile[]>("/logs/files", { signal });
export const listLogs = (filters: LogFilters, signal?: AbortSignal) =>
  http.get<LogPage>(`/logs${qs(filters)}`, { signal });
