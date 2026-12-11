export type RobotState = "idle" | "queued" | "running" | "done" | "failed" | "cancelled";

export function mascotState(statuses: string[]): RobotState {
  if (statuses.includes("running")) return "running";
  if (statuses.includes("queued")) return "queued";
  if (statuses.includes("failed")) return "failed";
  if (statuses.includes("cancelled")) return "cancelled";
  return statuses.length && statuses.every((status) => status === "done") ? "done" : "idle";
}

