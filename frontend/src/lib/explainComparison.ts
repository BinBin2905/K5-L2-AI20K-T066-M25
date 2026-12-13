import type { ConfusionMatrix, Summary } from "../api/schema";
import { fmtDelta } from "./format";

const actions = {
  misclassified: ["Nhầm lớp", "Kiểm tra ánh xạ ID và nhãn của các lớp dễ nhầm trước khi bổ sung mẫu phân biệt chúng."],
  mislocalized: ["Lệch khung", "Đối chiếu khung với GT, kiểm tra quy đổi tọa độ sau resize và padding trước khi huấn luyện lại."],
  fn: ["Bỏ sót", "Thử giảm ngưỡng confidence trên tập validation. Giữ thay đổi nếu recall tăng và số báo dư vẫn chấp nhận được."],
  fp: ["Báo dư", "Rà các khung trùng và ảnh nền. Thử tăng confidence trên tập validation rồi kiểm tra mức giảm recall."],
} as const;

function valid(cm: ConfusionMatrix) {
  const n = cm.labels.length;
  return n > 1 && Number.isInteger(cm.bg_index) && cm.bg_index >= 0 && cm.bg_index < n
    && new Set(cm.labels).size === n && cm.matrix.length === n
    && cm.matrix.every(row => row.length === n && row.every(x => Number.isSafeInteger(x) && x >= 0));
}

export function explainComparison(base: Summary, model: Summary) {
  const a = base.confusion_matrix, b = model.confusion_matrix;
  const x = base.detection_counts, y = model.detection_counts;
  if (!a || !b || !x || !y || !x.num_gt || !y.num_gt)
    return { reason: "Cần GT có đối tượng, ma trận và số lỗi của cả hai model." };
  if (!valid(a) || !valid(b)) return { reason: "Ma trận thiếu lớp hoặc có dữ liệu không hợp lệ." };
  if (base.failed_images || model.failed_images || base.evaluated_images !== model.evaluated_images
      || x.num_gt !== y.num_gt || a.labels.length !== b.labels.length)
    return { reason: "Kiểm tra ảnh lỗi, số ảnh đánh giá, GT và phạm vi lớp trước khi so sánh." };

  const order = a.labels.map((name, i) => i === a.bg_index ? b.bg_index : b.labels.indexOf(name));
  if (order.includes(-1) || new Set(order).size !== order.length)
    return { reason: "Hai ma trận khác lớp. Kiểm tra mapping và chạy lại cùng phạm vi lớp." };

  const cells: { label: string; before: number; after: number; delta: number }[] = [];
  for (const [i, row] of a.matrix.entries()) {
    const next = b.matrix[order[i]];
    if (i !== a.bg_index && row.reduce((s,v) => s+v, 0) !== next.reduce((s,v) => s+v, 0))
      return { reason: "Số GT theo lớp khác nhau. Kiểm tra lại bộ ảnh và mapping." };
    row.forEach((before, j) => {
      const after = next[order[j]];
      if (i === j || before === after) return;
      const label = (k: number) => k === a.bg_index ? "nền" : a.labels[k];
      cells.push({ label: label(i) + " → " + label(j), before, after, delta: after - before });
    });
  }
  const changes = (Object.keys(actions) as (keyof typeof actions)[]).map(key => ({
    label: actions[key][0], advice: actions[key][1], delta: y[key] - x[key],
    before: x[key], after: y[key],
  })).sort((l,r) => r.delta - l.delta);
  const total = changes.reduce((sum, change) => sum + change.delta, 0);
  const worst = changes[0];
  const best = changes[changes.length - 1];
  const advice = worst.delta > 0
    ? changes.filter(c => c.delta === worst.delta).map(c =>
        c.label + " tăng nhiều nhất (" + fmtDelta(c.delta, 0) + " thao tác). " + c.advice)
    : [cells.some(c => c.delta > 0)
      ? "Không nhóm lỗi nào tăng tổng số, nhưng có ô tăng. Rà lại các lớp này để tránh che khuất lỗi cục bộ."
      : "Không thấy nhóm lỗi nào tăng. Kiểm tra trên tập ảnh độc lập trước khi đổi model."];
  if (best.delta < 0) {
    const gains = changes.filter(c => c.delta === best.delta).map(c => c.label.toLowerCase());
    advice.unshift("Cải thiện nhiều nhất ở " + gains.join(" và ") + " (giảm " + -best.delta + " lần mỗi loại).");
  }
  // The sweep filters existing predictions. Recheck the threshold in a fresh run.
  const recall = y.recall, rate = model.correction_rate;
  if (y.fp > x.fp && recall != null && rate != null) {
    const point = model.threshold_sweep?.filter(p => p.recall != null && p.recall >= recall
      && p.correction_rate != null && p.correction_rate < rate && p.num_pred != null && p.num_pred < y.num_pred)
      .sort((a,b) => a.correction_rate! - b.correction_rate!)[0];
    if (point) advice.push("Thử lại với confidence " + point.conf + ". Khi lọc dự đoán có sẵn, số khung giảm từ "
      + y.num_pred + " xuống " + point.num_pred + " mà recall không giảm và tỷ lệ sửa thấp hơn.");
  }
  return { total, changes, advice, cells: cells.sort((l,r) => Math.abs(r.delta) - Math.abs(l.delta)) };
}
