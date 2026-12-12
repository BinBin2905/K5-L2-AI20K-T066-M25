// Glossary nguồn sự thật duy nhất — dùng cho MetricLabel, InfoTip, GuideDrawer, delta màu.
// Mọi nội dung chú thích chỉ lấy từ đây; không viết thêm ở component.

export type MetricKey =
  | "mAP"
  | "mAP_50"
  | "mAP_75"
  | "mAP_small"
  | "mAP_medium"
  | "mAP_large"
  | "precision"
  | "recall"
  | "f1"
  | "correction_rate"
  | "correction_ops"
  | "class_fix"
  | "box_fix"
  | "delete"
  | "add"
  | "tp"
  | "fp"
  | "fn"
  | "misclassified"
  | "mislocalized"
  | "latency_p50"
  | "latency_p95"
  | "fps"
  | "latency_stages"
  | "confusion_matrix"
  | "threshold_sweep"
  | "best_f1_conf"
  | "ap_per_class"
  | "delta"
  | "iou";

export type ParamKey =
  | "conf_threshold"
  | "eval_conf"
  | "iou_threshold"
  | "correction_iou"
  | "classes"
  | "class_map"
  | "device"
  | "skip_missing_gt"
  | "slot"
  | "series"
  | "round"
  | "ann_format"
  | "gt_geometry"
  | "link"
  | "display_name"
  | "upload_name"
  | "revision"
  | "content_hash"
  | "btn_kem_gt"
  | "btn_import_path"
  | "btn_replace"
  | "btn_delete_upload"
  | "btn_run"
  | "btn_cancel"
  | "btn_accept_reject"
  | "btn_export_txt"
  | "baseline"
  | "rounds";

export type WarningKey =
  | "no_gt"
  | "cuda_unavailable_fallback_cpu"
  | "classes_not_in_model"
  | "device_mismatch"
  | "class_set_mismatch";

export type ErrorKey =
  | "images_required"
  | "invalid_gt"
  | "too_many_files"
  | "too_large"
  | "already_linked"
  | "upload_in_use"
  | "model_in_use"
  | "model_exists"
  | "unfair_compare"
  | "dataset_changed"
  | "series_config_conflict"
  | "slot_conflict"
  | "already_in_series"
  | "job_not_done"
  | "upload_missing"
  | "import_not_allowed";

export type HigherIsBetter = "high" | "low" | null;

export interface MetricEntry {
  meaning: string;
  howToRead: string;
  example: string;
  higherIsBetter: HigherIsBetter;
}

export interface ParamEntry {
  meaning: string;
  example: string;
}

export const METRIC_LABELS: Record<MetricKey, string> = {
  mAP: "mAP",
  mAP_50: "mAP@50",
  mAP_75: "mAP@75",
  mAP_small: "mAP small",
  mAP_medium: "mAP medium",
  mAP_large: "mAP large",
  precision: "Precision",
  recall: "Recall",
  f1: "F1",
  correction_rate: "Correction rate",
  correction_ops: "Correction ops",
  class_fix: "Class fix",
  box_fix: "Box fix",
  delete: "Delete (FP)",
  add: "Add (FN)",
  tp: "TP",
  fp: "FP",
  fn: "FN",
  misclassified: "Misclassified",
  mislocalized: "Mislocalized",
  latency_p50: "P50 (ms)",
  latency_p95: "P95 (ms)",
  fps: "FPS",
  latency_stages: "Latency stages",
  confusion_matrix: "Confusion matrix",
  threshold_sweep: "Threshold sweep",
  best_f1_conf: "Best F1 conf",
  ap_per_class: "AP per class",
  delta: "Δ",
  iou: "IoU",
};

export const GLOSSARY_METRICS: Record<MetricKey, MetricEntry> = {
  mAP: {
    meaning: "Độ chính xác phát hiện tổng thể, chấm khắt khe (IoU 0.50–0.95).",
    howToRead: "Cao hơn là tốt.",
    example: "A 0.34, B 0.30 → A tốt hơn.",
    higherIsBetter: "high",
  },
  mAP_50: {
    meaning: "Như mAP nhưng chỉ cần box chồng GT ≥ 50%.",
    howToRead: "Cao là tốt; thường cao hơn mAP.",
    example: "0.52 so với mAP 0.34 là bình thường.",
    higherIsBetter: "high",
  },
  mAP_75: {
    meaning: "Như mAP nhưng đòi box chồng GT ≥ 75%.",
    howToRead: "Cao = box vẽ khít.",
    example: "mAP_50 cao, mAP_75 thấp → box còn lệch.",
    higherIsBetter: "high",
  },
  mAP_small: {
    meaning: "mAP riêng cho vật nhỏ / vừa / lớn.",
    howToRead: "small thấp = hay sót vật nhỏ.",
    example: "Đèn giao thông xa thường là small.",
    higherIsBetter: "high",
  },
  mAP_medium: {
    meaning: "mAP riêng cho vật nhỏ / vừa / lớn.",
    howToRead: "small thấp = hay sót vật nhỏ.",
    example: "Đèn giao thông xa thường là small.",
    higherIsBetter: "high",
  },
  mAP_large: {
    meaning: "mAP riêng cho vật nhỏ / vừa / lớn.",
    howToRead: "small thấp = hay sót vật nhỏ.",
    example: "Đèn giao thông xa thường là small.",
    higherIsBetter: "high",
  },
  precision: {
    meaning: "Trong các box model đưa ra, bao nhiêu % đúng.",
    howToRead: "Cao = ít box thừa.",
    example: "0.62 → 62/100 box đúng.",
    higherIsBetter: "high",
  },
  recall: {
    meaning: "Trong vật thật (GT), model tìm đúng được bao nhiêu %.",
    howToRead: "Cao = ít sót.",
    example: "0.67 → tìm đúng 67/100 vật.",
    higherIsBetter: "high",
  },
  f1: {
    meaning: "Điểm cân bằng giữa precision và recall.",
    howToRead: "Cao là tốt.",
    example: "P 0.62, R 0.67 → F1 0.64.",
    higherIsBetter: "high",
  },
  correction_rate: {
    meaning: "Số thao tác sửa nhãn trên mỗi vật thật.",
    howToRead: "Thấp = đỡ việc sửa; có thể > 1.",
    example: "0.59 → ~59 lần sửa cho 100 vật.",
    higherIsBetter: "low",
  },
  correction_ops: {
    meaning: "4 loại sửa: đổi class, chỉnh box, xóa box thừa, vẽ thêm box sót.",
    howToRead: "Cột cao nhất là điểm yếu của model.",
    example: "delete cao → nhiều box thừa.",
    higherIsBetter: "low",
  },
  class_fix: {
    meaning: "Đúng vị trí nhưng sai class → đổi nhãn.",
    howToRead: "Thấp là tốt.",
    example: "Xe tải bị gắn nhãn xe hơi.",
    higherIsBetter: "low",
  },
  box_fix: {
    meaning: "Đúng class nhưng box lệch → chỉnh khung.",
    howToRead: "Thấp là tốt.",
    example: "Box lệch sang một bên.",
    higherIsBetter: "low",
  },
  delete: {
    meaning: "Box thừa không khớp GT → xóa (FP).",
    howToRead: "Thấp là tốt.",
    example: "Nhận nhầm bóng cây là xe.",
    higherIsBetter: "low",
  },
  add: {
    meaning: "Vật thật bị sót → vẽ thêm (FN).",
    howToRead: "Thấp là tốt.",
    example: "Người đi bộ nhỏ không được phát hiện.",
    higherIsBetter: "low",
  },
  tp: {
    meaning: "Box đúng class và chồng GT ≥ correction_iou.",
    howToRead: "Cao là tốt.",
    example: "5100 box đúng.",
    higherIsBetter: "high",
  },
  fp: {
    meaning: "Box thừa, không khớp GT nào.",
    howToRead: "Thấp là tốt.",
    example: "1925 box thừa.",
    higherIsBetter: "low",
  },
  fn: {
    meaning: "Vật thật bị sót.",
    howToRead: "Thấp là tốt.",
    example: "1364 vật bị sót.",
    higherIsBetter: "low",
  },
  misclassified: {
    meaning: "Đúng vị trí, sai class.",
    howToRead: "Thấp là tốt.",
    example: "340 box sai nhãn.",
    higherIsBetter: "low",
  },
  mislocalized: {
    meaning: "Đúng class, box lệch (IoU từ 0.1 đến dưới correction_iou).",
    howToRead: "Thấp là tốt.",
    example: "850 box cần chỉnh khung.",
    higherIsBetter: "low",
  },
  latency_p50: {
    meaning: "Nửa số ảnh xử lý nhanh hơn mức này (ms).",
    howToRead: "Thấp = nhanh.",
    example: "P50 18 ms.",
    higherIsBetter: "low",
  },
  latency_p95: {
    meaning: "95% ảnh xử lý nhanh hơn mức này (ms).",
    howToRead: "Cách xa P50 = thỉnh thoảng chậm.",
    example: "P50 18, P95 25 ms.",
    higherIsBetter: "low",
  },
  fps: {
    meaning: "Số ảnh xử lý mỗi giây (1000 / latency trung bình).",
    howToRead: "Cao = nhanh.",
    example: "54 FPS ≈ 18 ms/ảnh.",
    higherIsBetter: "high",
  },
  latency_stages: {
    meaning: "Thời gian chia 3 phần: tiền xử lý, suy luận, hậu xử lý (ms).",
    howToRead: "Không gồm đọc ảnh, ghi file.",
    example: "Suy luận 14.5 ms là phần lớn.",
    higherIsBetter: "low",
  },
  confusion_matrix: {
    meaning: 'Hàng = vật thật, cột = model dự đoán, thêm "background".',
    howToRead: "Đường chéo = đúng; cột bg = sót; hàng bg = thừa.",
    example: "Hàng car, cột truck = nhầm xe hơi thành xe tải.",
    higherIsBetter: null,
  },
  threshold_sweep: {
    meaning: "Kết quả khi giữ box ở các ngưỡng tin cậy 0.1 → 0.9.",
    howToRead: "Chọn ngưỡng có F1 cao hoặc corr_rate thấp.",
    example: "Ngưỡng 0.5 cho F1 cao nhất.",
    higherIsBetter: null,
  },
  best_f1_conf: {
    meaning: "Ngưỡng tin cậy cho F1 cao nhất.",
    howToRead: "Có thể dùng làm conf_threshold.",
    example: "0.5 → chạy với conf 0.5.",
    higherIsBetter: null,
  },
  ap_per_class: {
    meaning: "AP của từng class.",
    howToRead: '"–" = class không có GT, không tính vào mAP.',
    example: "car 0.62, truck 0.39 → truck yếu hơn.",
    higherIsBetter: "high",
  },
  delta: {
    meaning: "Chênh lệch so với mốc so sánh (baseline).",
    howToRead: "mAP, FPS tăng tốt; latency, corr_rate giảm tốt.",
    example: "mAP +0.03 = tốt hơn 3 điểm.",
    higherIsBetter: null,
  },
  iou: {
    meaning: "Mức chồng lấp 2 box = phần giao / phần hợp.",
    howToRead: "1 = trùng khít, 0 = không chạm.",
    example: "0.5 = chồng khoảng một nửa.",
    higherIsBetter: null,
  },
};

export const GLOSSARY_PARAMS: Record<ParamKey, ParamEntry> = {
  conf_threshold: {
    meaning: "Chỉ giữ box có độ tin cậy ≥ ngưỡng (prelabel, preview).",
    example: "0.25 bỏ box dưới 25%.",
  },
  eval_conf: {
    meaning: "Ngưỡng thấp để tính mAP đúng chuẩn COCO. Thường giữ nguyên.",
    example: "0.001",
  },
  iou_threshold: {
    meaning: "NMS: 2 box chồng nhau hơn mức này thì chỉ giữ 1.",
    example: "0.7",
  },
  correction_iou: {
    meaning: "Box dự đoán coi là khớp GT khi IoU ≥ mức này.",
    example: "0.5",
  },
  classes: {
    meaning: "Chỉ chạy và đánh giá các class này. Để trống = tất cả.",
    example: "car, truck hoặc 2, 7",
  },
  class_map: {
    meaning: "Nối tên class GT với id class của model khi tên khác nhau.",
    example: '{"pedestrian": 0}',
  },
  device: {
    meaning: "cuda = GPU, cpu = CPU. Không có GPU sẽ tự chạy CPU.",
    example: "cuda",
  },
  skip_missing_gt: {
    meaning: "Ảnh không có file GT thì bỏ khỏi tính điểm.",
    example: "Bật",
  },
  slot: {
    meaning:
      "Vị trí A/B của model trong một lượt. Lượt sau đặt model mới vào cùng slot để so với lượt trước.",
    example: "A = YOLO, B = RT-DETR",
  },
  series: {
    meaning:
      "Nhóm các lượt dùng chung dữ liệu và cấu hình để so sánh công bằng.",
    example: "Lượt 1 = chưa train, lượt 2 = sau train.",
  },
  round: {
    meaning: "Số thứ tự lượt trong series, hệ thống tự đánh số.",
    example: "Round 2",
  },
  ann_format: {
    meaning: "Định dạng GT bạn tải lên. Khác YOLO sẽ được chuyển sang YOLO.",
    example: "supervisely",
  },
  gt_geometry: {
    meaning:
      "Loại hình tính là GT (chỉ cho supervisely, datasetninja). Mặc định rectangle.",
    example: "rectangle",
  },
  link: {
    meaning: "Liên kết bộ ảnh với GT để dễ quản lý. Khi chạy vẫn phải chọn GT.",
    example: "bdd_val_200 ↔ bdd_val_200_gt",
  },
  display_name: {
    meaning: "Tên hiển thị của model.",
    example: "yolo26m – chưa train",
  },
  upload_name: { meaning: "Tên bộ dữ liệu.", example: "bdd_val_200" },
  revision: {
    meaning: "Số lần nội dung bị thay. Tăng 1 sau mỗi lần Replace.",
    example: "revision 2",
  },
  content_hash: {
    meaning: "Mã nhận dạng nội dung bộ dữ liệu.",
    example: "a3f9…",
  },
  btn_kem_gt: {
    meaning: "Tải ảnh và GT cùng lúc, tự liên kết.",
    example: "images.zip + gt.zip",
  },
  btn_import_path: {
    meaning:
      "Lấy dữ liệu từ thư mục trên máy chủ (phải nằm trong danh sách cho phép).",
    example: "D:\\data\\bdd_val",
  },
  btn_replace: {
    meaning:
      "Thay nội dung, giữ nguyên id. Revision tăng 1; series cũ có thể báo dữ liệu đã đổi.",
    example: "Chọn file mới → Replace",
  },
  btn_delete_upload: {
    meaning: "Mặc định xóa cả bộ được liên kết. Bỏ chọn để chỉ xóa bộ này.",
    example: "—",
  },
  btn_run: {
    meaning: "Chạy 1–2 model lần lượt trên cùng dữ liệu.",
    example: "A = yolo26m, B = rtdetr-l",
  },
  btn_cancel: {
    meaning:
      "Job đang chờ hủy ngay; job đang chạy dừng sớm và vẫn ghi kết quả phần đã xử lý.",
    example: "—",
  },
  btn_accept_reject: {
    meaning: "Accept giữ box; Reject loại box khỏi file xuất.",
    example: "—",
  },
  btn_export_txt: {
    meaning: "Xuất box đã giữ hoặc sửa thành YOLO .txt. Chưa lưu lên server.",
    example: "image_001.txt",
  },
  baseline: {
    meaning: "first: so với lượt đầu. previous: so với lượt liền trước.",
    example: "Lượt 3 với previous = so với lượt 2.",
  },
  rounds: { meaning: "Chọn các lượt cần so sánh.", example: "1,2" },
};

export const WARNING_HINTS: Record<WarningKey, string> = {
  no_gt:
    'Chạy không có GT nên mAP, correction_rate là "–". Chọn GT khi chạy để có số liệu.',
  cuda_unavailable_fallback_cpu:
    "Không có CUDA, đã chạy bằng CPU. Latency không so được với job chạy GPU.",
  classes_not_in_model:
    "Có class bạn nhập không tồn tại trong model. Kiểm tra lại tên hoặc id.",
  device_mismatch:
    "Hai job chạy trên thiết bị khác nhau, latency không công bằng. Chạy lại cùng thiết bị.",
  class_set_mismatch:
    "Tập class được đánh giá khác nhau, mAP có thể lệch. Dùng cùng danh sách classes.",
};

export const ERROR_HINTS: Record<ErrorKey, string> = {
  images_required:
    'GT định dạng này cần bộ ảnh. Dùng "Kèm GT" hoặc liên kết GT với bộ ảnh.',
  invalid_gt: "COCO cần đúng 1 file .json.",
  too_many_files: "Tối đa 5000 file và 2GB mỗi lần. Chia nhỏ dữ liệu.",
  too_large: "Tối đa 5000 file và 2GB mỗi lần. Chia nhỏ dữ liệu.",
  already_linked: "Bộ này đã có liên kết. Chọn bộ chưa liên kết.",
  upload_in_use: "Đang có job dùng. Hủy job rồi thử lại.",
  model_in_use: "Đang có job dùng. Hủy job rồi thử lại.",
  model_exists: "Tên file đã tồn tại. Đổi tên file rồi tải lại.",
  unfair_compare:
    "Hai job khác cấu hình nên không so được. Chạy lại với cùng cấu hình.",
  dataset_changed:
    "Dữ liệu đã bị thay so với lúc tạo series. Dùng lại dữ liệu cũ hoặc tạo series mới.",
  series_config_conflict:
    "Cấu hình khác với series. Dùng đúng cấu hình của series.",
  slot_conflict: "Hai model trùng slot. Gán A và B khác nhau.",
  already_in_series: "Job đã thuộc series khác.",
  job_not_done: "Đợi job chạy xong rồi thử lại.",
  upload_missing: "Dữ liệu nguồn đã bị xóa.",
  import_not_allowed: "Đường dẫn nằm ngoài thư mục được phép.",
};

export interface PageGuideEntry {
  steps: string[];
  example: string;
}

export const PAGE_GUIDES: Record<
  "library" | "benchmark" | "workspace" | "reports",
  PageGuideEntry
> = {
  library: {
    steps: [
      "Tải ảnh (.zip).",
      'Tải GT, hoặc bật "Kèm GT" để tải cùng lúc.',
      "Tải model .pt hoặc .onnx (tùy chọn).",
    ],
    example: "bdd_val_200.zip + bdd_val_200_gt.zip",
  },
  benchmark: {
    steps: [
      "Chọn series hoặc chạy lẻ.",
      "Chọn bộ ảnh + GT.",
      "Chọn 1–2 model, runner từng slot và kiểm tra mapping GT.",
      "Bấm Chạy, đợi xong để xem so sánh.",
    ],
    example: "A = yolo26m.pt, B = rtdetr-l.pt",
  },
  workspace: {
    steps: [
      "Chọn job đã xong.",
      "Chọn ảnh.",
      "Xem GT (nét đứt) và dự đoán.",
      "Accept/Reject, chỉnh box, tải .txt.",
    ],
    example: "image_001.jpg → accept 3 box, reject 1",
  },
  reports: {
    steps: [
      "Series: xem các lượt, chọn baseline, tải CSV.",
      "Jobs: lịch sử, sửa ghi chú, xóa.",
    ],
    example: 'Series "bdd round 1-3" → CSV',
  },
};

export interface WorkflowStep {
  label: string;
  detail: string;
  example?: string;
  link?: string;
}

export const WORKFLOW_STEPS: WorkflowStep[] = [
  {
    label: "Dữ liệu",
    detail: "Tải ảnh + GT ở Library.",
    example: "200 ảnh BDD100K + nhãn.",
    link: "/library",
  },
  {
    label: "Model",
    detail: "Chọn file .pt hoặc .onnx và runner tương ứng.",
    example: "yolo26m.pt, rtdetr-l.pt.",
    link: "/library",
  },
  {
    label: "Chạy lượt 1",
    detail: "2 model (A, B) trên cùng dữ liệu, xem so sánh.",
    example: "A = YOLO, B = RT-DETR.",
    link: "/benchmark",
  },
  {
    label: "Train model",
    detail: "Làm ngoài hệ thống, rồi tải model mới lên.",
  },
  {
    label: "Chạy lượt 2 trong series",
    detail:
      "Đặt model mới vào cùng slot, xem delta so với lượt 1. Dữ liệu đánh giá không được nằm trong tập train.",
    link: "/reports",
  },
];
