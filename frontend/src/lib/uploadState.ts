export type Picker = { label: string; accept: string; multiple?: boolean; folders?: boolean; limit: number };
export type Status = "empty" | "selected" | "sending" | "processing" | "done" | "error" | "cancelled";
export type Action = Status;

export function validateSelection(files: File[], picker: Pick<Picker, "accept" | "limit">) {
  const invalid = files.find((file) => !picker.accept.split(",").some((ext) => file.name.toLowerCase().endsWith(ext)));
  if (invalid) return `Đuôi file không hợp lệ: ${invalid.name} (${picker.accept})`;
  if (files.length > 5000) return "Vượt giới hạn 5.000 file.";
  if (files.reduce((sum, file) => sum + file.size, 0) > picker.limit * 1024 ** 3)
    return `Tổng dung lượng vượt ${picker.limit} GiB.`;
  if (files.length > 1 && files.some((file) => file.name.toLowerCase().endsWith(".zip")))
    return "Chọn một ZIP hoặc các file lẻ.";
  return "";
}

export function uploadStatus(state: Status, action: Action): Status {
  if (action === "empty" || action === "selected") return action;
  if (action === "sending") return ["selected", "done", "error", "cancelled"].includes(state) ? action : state;
  if (action === "processing") return state === "sending" ? action : state;
  return state === "sending" || state === "processing" ? action : state;
}

