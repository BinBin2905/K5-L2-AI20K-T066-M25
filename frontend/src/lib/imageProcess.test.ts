import { expect, it } from "vitest";
import { imageProcess } from "./imageProcess";

it("distinguishes a new TAR receipt from completed inspection without offering approval", () => {
  const item = { fixture: false, state: "quarantined", history: ["quarantined"] };
  expect(imageProcess(item, false)).toMatchObject({ stage: 0, state: "active" });
  item.history.push("scanning", "quarantined");
  expect(imageProcess(item, false)).toMatchObject({ stage: 2, state: "done", steps: ["Tiếp nhận", "Đọc cấu trúc", "Cách ly"] });
  expect(imageProcess({ ...item, state: "rejected" }, true).state).toBe("stopped");
});

it("shows the next action for each role and stops on failure or revocation", () => {
  const item = { fixture: true, state: "pending_review", history: ["testing", "pending_review"] };
  expect(imageProcess(item, false).detail).toContain("người duyệt");
  expect(imageProcess(item, true).detail).toContain("đối chiếu");
  expect(imageProcess({ ...item, state: "rejected" }, false)).toMatchObject({ stage: 2, state: "stopped" });
  expect(imageProcess({ ...item, state: "failed", history: ["testing"] }, false)).toMatchObject({ stage: 1, state: "stopped" });
  expect(imageProcess({ ...item, state: "ready" }, false).state).toBe("done");
  expect(imageProcess({ ...item, state: "revoked" }, false).state).toBe("stopped");
});

it("shows the actual registry phase and stops at a rejected image ID", () => {
  const item = {fixture: true, reference: "ghcr.io/test/model:v1", history: ["received","pulling"], state: "pulling"};
  expect(imageProcess(item, false)).toMatchObject({stage: 1, state: "active"});
  item.history.push("inspecting","verifying","rejected");
  expect(imageProcess({...item, state:"rejected"}, true)).toMatchObject({stage: 3, state:"stopped"});
  item.history.push("received", "pulling");
  expect(imageProcess(item, false)).toMatchObject({stage: 1, state: "active"});
});
