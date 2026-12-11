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
        kind: "job" | "upload";
        label: string;
      };
      if (!event.id || !Object.hasOwn(stateLabels, event.state)) return;
      const [state, label] = stateLabels[event.state];
      const operation = event.kind === "job" ? "Benchmark" : "Upload";
      report(event.id, `${operation} · ${event.label} · ${label}.`, state, event, true);
    } catch { /* Ignore an invalid event without closing the stream. */ }
  };
  return () => stream.close();
}
