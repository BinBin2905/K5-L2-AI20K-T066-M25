import { apiUrl } from "./client";
import type { RobotState } from "../lib/mascotState";

export type EventProgress = { progress?: number | null; eta_seconds?: number | null };

export const newEventId = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
  byte.toString(16).padStart(2, "0")).join("");

const stateLabels = {
  queued: ["queued", "đang chờ"],
  uploading: ["running", "đang tải lên"],
  processing: ["running", "đang xử lý"],
  running: ["running", "đang chạy"],
  done: ["done", "đã hoàn tất"],
  failed: ["failed", "thất bại"],
  cancelled: ["cancelled", "đã hủy"],
} as const satisfies Record<string, [RobotState, string]>;

export function subscribeEvents(report: (
  id: string, message: string, state: RobotState, progress?: EventProgress, fromServer?: boolean,
) => void) {
  const stream = new EventSource(apiUrl("/events"));
  stream.onmessage = ({ data }: MessageEvent<string>) => {
    try {
      const event = JSON.parse(data) as EventProgress & {
        id: string;
        state: keyof typeof stateLabels;
        stage?: "prepare" | "predict" | "report";
        kind: "job" | "upload";
        label: string;
      };
      if (!event.id || !Object.hasOwn(stateLabels, event.state)) return;
      const [state, label] = stateLabels[event.state];
      const operation = event.kind === "job" ? "Benchmark" : "Upload";
      const activity = event.kind === "job" && state === "running" && event.stage
        ? { prepare: "đang chuẩn bị", predict: "đang dự đoán", report: "đang tổng hợp báo cáo" }[event.stage] : label;
      report(event.id, `${operation} · ${event.label} · ${activity}.`, state, event, true);
    } catch { /* Ignore an invalid event without closing the stream. */ }
  };
  return () => stream.close();
}
