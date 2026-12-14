export function imageProcess(item: { fixture: boolean; state: string; history: string[]; reference?: string; report?: string }, reviewer: boolean, demo = false) {
  const { fixture, state } = item;
  const history = item.history.slice(Math.max(0, item.history.lastIndexOf(item.reference ? "received" : "quarantined")));
  if (item.reference) {
    const steps = ["Tiếp nhận", "Pull", "Cấu hình", "Image ID", "Kiểm thử", "Xét duyệt", "Sẵn sàng"];
    const states = ["received", "pulling", "inspecting", "verifying", "testing", "pending_review", "ready"];
    const stopped = ["failed", "rejected", "revoked"].includes(state);
    const stage = state === "approved" ? 6 : Math.max(0, ...history.map(s => states.indexOf(s)));
    const detail = state === "ready" ? "Mở Benchmark để tạo container riêng cho job. Container được thu hồi khi kết thúc."
      : state === "pending_review" ? reviewer ? "Đối chiếu Image ID, lớp và kết quả thử trước khi duyệt." : "Chờ người duyệt kiểm tra báo cáo."
      : state === "revoked" ? "Image đã bị thu hồi." : state === "rejected" && stage === 5 ? "Người duyệt đã từ chối image."
      : item.report;
    return { steps, stage, detail, state: stopped ? "stopped" : state === "ready" ? "done" : state === "pending_review" ? "waiting" : "active" } as const;
  }
  const steps = fixture ? ["Tiếp nhận", "Kiểm thử", "Xét duyệt", "Sẵn sàng"] : ["Tiếp nhận", "Đọc cấu trúc", "Cách ly"];
  if (state === "ready") return { steps, stage: 3, state: "done", detail: demo ? "Mẫu đã được duyệt. Mở Benchmark để chạy." : reviewer
    ? "Mẫu đã được duyệt. Người gửi có thể mở Benchmark bằng khóa gửi."
    : "Mở Benchmark, chọn bộ ảnh và nhập lại khóa người gửi để chạy mẫu." } as const;
  if (state === "revoked") return { steps, stage: 3, state: "stopped", detail: "Mẫu đã bị thu hồi. Chọn phiên bản khác để chạy." } as const;
  if (state === "failed" || state === "rejected") return { steps, stage: fixture && history.includes("pending_review") ? 2 : 1,
    state: "stopped", detail: fixture ? "Mở báo cáo để xem lý do. Chọn Sửa image để kiểm tra lại." : "Mở báo cáo kiểm tra để xem lý do từ chối TAR." } as const;
  if (state === "pending_review") return { steps, stage: 2, state: "waiting", detail: reviewer
    ? "Mở báo cáo, đối chiếu lớp và mã mẫu với thông tin từ quản trị viên trước khi duyệt."
    : "Gửi tên và phiên bản cho người duyệt. Danh sách tự cập nhật khi có quyết định." } as const;
  if (state === "approved") return { steps, stage: 3, state: "active", detail: "Đang cập nhật thư viện." } as const;
  if (!fixture && state === "quarantined" && item.history.includes("scanning"))
    return { steps, stage: 2, state: "done", detail: "Đã kiểm tra cấu trúc. TAR vẫn nằm trong khu cách ly và không thể chạy Benchmark." } as const;
  return { steps, stage: state === "quarantined" ? 0 : 1, state: "active",
    detail: state === "testing" ? "Đang kiểm tra kết nối, danh sách lớp và dự đoán trên ảnh thử." : "Đã nhận yêu cầu. Hệ thống tự cập nhật kết quả kiểm tra." } as const;
}
