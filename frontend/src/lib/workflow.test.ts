import { describe, expect, it } from "vitest";
import { METRIC_GROUPS } from "../content/metricGroups";
import { mascotState } from "./mascotState";
import { sameSlots } from "./seriesSlots";
import { uploadStatus } from "./uploadState";

describe("vòng đời tải lên", () => {
  it("chỉ gửi khi đã chọn và kết thúc sau khi server trả kết quả", () => {
    expect(uploadStatus("empty", "sending")).toBe("empty");
    const selected = uploadStatus("empty", "selected");
    const sending = uploadStatus(selected, "sending");
    const processing = uploadStatus(sending, "processing");
    expect([selected, sending, processing, uploadStatus(processing, "done")])
      .toEqual(["selected", "sending", "processing", "done"]);
    expect(uploadStatus("done", "empty")).toBe("empty");
  });

  it("thử lại khi lỗi mạng, lỗi server hoặc người dùng hủy", () => {
    for (const state of ["sending", "processing"] as const) {
      expect(uploadStatus(uploadStatus(state, "error"), "sending")).toBe("sending");
    }
    expect(uploadStatus(uploadStatus("sending", "cancelled"), "sending")).toBe("sending");
    expect(uploadStatus("processing", "cancelled")).toBe("cancelled");
    expect(uploadStatus("done", "processing")).toBe("done");
  });
});

it("đòi hỏi hai Series có đúng cùng tập slot", () => {
  expect(sameSlots(["A", "B"], ["B", "A"])).toBe(true);
  expect(sameSlots(["A", "B"], ["A"])).toBe(false);
  expect(sameSlots(["A", "B"], ["A", "C"])).toBe(false);
  expect(sameSlots(["A", "A"], ["A", "B"])).toBe(false);
});

it("tách threshold theo nhóm Precision/Recall/F1 và sửa nhãn", () => {
  expect(new Set(METRIC_GROUPS.map((group) => group.id)).size).toBe(7);
  expect(METRIC_GROUPS.find((group) => group.id === "prf")?.sweep).toEqual(["precision", "recall", "f1"]);
  expect(METRIC_GROUPS.find((group) => group.id === "correction")?.sweep).toEqual(["correction_rate"]);
});

it("robot ưu tiên job đang hoạt động và phản ánh kết quả cuối", () => {
  expect(mascotState([])).toBe("idle");
  expect(mascotState(["queued", "failed"])).toBe("queued");
  expect(mascotState(["queued", "running"])).toBe("running");
  expect(mascotState(["done", "done"])).toBe("done");
  expect(mascotState(["failed", "done"])).toBe("failed");
  expect(mascotState(["cancelled", "done"])).toBe("cancelled");
});
