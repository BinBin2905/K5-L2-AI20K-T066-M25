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
  | "request_mean"
  | "request_p95"
  | "request_fps"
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
  | "runner_fallback_cpu"
  | "no_gt"
  | "cuda_unavailable_fallback_cpu"
  | "classes_not_in_model"
  | "device_mismatch"
  | "class_set_mismatch";

export type ErrorKey = keyof typeof ERROR_HINTS;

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
  mAP_50: "mAP@0.50",
  mAP_75: "mAP@0.75",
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
  request_mean: "Request mean (ms)",
  request_p95: "Request P95 (ms)",
  request_fps: "Request FPS",
  latency_stages: "Latency stages",
  confusion_matrix: "Confusion Matrix",
  threshold_sweep: "Threshold sweep",
  best_f1_conf: "Best F1 confidence threshold",
  ap_per_class: "AP per class",
  delta: "Δ",
  iou: "IoU",
};

export const GLOSSARY_METRICS: Record<MetricKey, MetricEntry> = {
  request_mean: {
    meaning: "Thời gian trung bình cho một yêu cầu dự đoán thành công, gồm mã hóa PNG, truyền ảnh và nhận kết quả.",
    howToRead: "So trên cùng bộ ảnh và điều kiện mạng, tính cả ảnh đầu.",
    example: "Hai lần gọi mất 80 và 120 ms cho trung bình 100 ms.", higherIsBetter: "low",
  },
  request_p95: {
    meaning: "Mốc thời gian mà ít nhất 95% yêu cầu dự đoán thành công không vượt quá.",
    howToRead: "P95 cao hơn nhiều so với trung bình gợi ý có ảnh xử lý chậm.",
    example: "P95 180 ms nghĩa là ít nhất 95% yêu cầu xong sau ≤ 180 ms.", higherIsBetter: "low",
  },
  request_fps: {
    meaning: "Số ảnh mỗi giây ước tính khi worker gọi API tuần tự, gồm cả thời gian truyền dữ liệu.",
    howToRead: "Lấy 1.000 chia cho Request mean. Tính cả truyền dữ liệu.",
    example: "125 ms mỗi ảnh tương ứng 8 ảnh/giây.", higherIsBetter: "high",
  },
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
    howToRead: "Chọn ngưỡng có F1 cao hoặc correction_rate thấp.",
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
    howToRead: "Ưu tiên mAP, FPS cao và latency, correction_rate thấp.",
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
    meaning: "Điểm confidence tối thiểu để giữ khung cho nhãn dự đoán. Khi có GT, M25 cũng dùng các khung này để tính Precision, Recall, F1 và Confusion Matrix.",
    example: "Đặt 0.25 thì khung có điểm 0.20 bị loại khỏi nhãn, nhưng vẫn có thể được tính vào mAP.",
  },
  eval_conf: {
    meaning: "Điểm confidence tối thiểu khi suy luận để giữ dự đoán cho mAP. Đặt eval_conf ≤ conf_threshold để không bỏ sớm các khung có điểm thấp.",
    example: "Với 0.001, khung có điểm 0.20 vẫn được xét khi tính mAP nếu model trả về khung đó.",
  },
  iou_threshold: {
    meaning: "Ngưỡng IoU giữa các khung dự đoán khi runner hỗ trợ Non-Maximum Suppression (NMS). NMS ưu tiên khung có điểm cao hơn.",
    example: "Với ngưỡng 0.70, hai khung cùng lớp có IoU 0.85 thường chỉ còn khung có điểm cao hơn.",
  },
  correction_iou: {
    meaning: "Ngưỡng IoU để ghép khung dự đoán với Ground Truth (GT) khi đếm lỗi và ước tính số lần sửa. mAP dùng dải IoU riêng.",
    example: "Với ngưỡng 0.50, khung đúng lớp có IoU 0.60 với GT chưa ghép có thể được tính là TP.",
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
    meaning: "Chọn CUDA hoặc CPU cho checkpoint. API tự quyết định thiết bị. ZIP dùng kết quả có sẵn.",
    example: "cuda",
  },
  skip_missing_gt: {
    meaning: "Ảnh không có file GT thì bỏ khỏi tính điểm.",
    example: "Bật",
  },
  slot: {
    meaning:
      "Vị trí A–H của model trong một lượt. Lượt sau đặt model mới vào cùng slot để so với lượt trước.",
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
    meaning: "Chạy 1–8 model trên cùng dữ liệu.",
    example: "A = yolo26m, B = rtdetr-l",
  },
  btn_cancel: {
    meaning:
      "Job đang chờ hủy ngay; job đang chạy dừng sớm và vẫn ghi kết quả phần đã xử lý.",
    example: "—",
  },
  btn_accept_reject: {
    meaning: "Accept đánh dấu đã duyệt. Reject loại khung khỏi file YOLO. Khung đang chờ vẫn được xuất.",
    example: "—",
  },
  btn_export_txt: {
    meaning: "Tải các khung chưa bị Reject của ảnh hiện tại, gồm cả khung đang chờ. Chỉnh sửa chỉ lưu trong phiên.",
    example: "image_001.txt",
  },
  baseline: {
    meaning: "first: so với lượt đầu. previous: so với lượt liền trước.",
    example: "Lượt 3 với previous = so với lượt 2.",
  },
  rounds: { meaning: "Chọn các lượt cần so sánh.", example: "1,2" },
};

export const WARNING_HINTS: Record<WarningKey, string> = {
  runner_fallback_cpu: "Kiểm tra thiết bị và khả năng hỗ trợ CUDA của runner trước khi so tốc độ.",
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

export const ERROR_HINTS = {
  analysis_classes: "Đối chiếu số lượng GT từng lớp giữa hai lượt và kiểm tra mapping.",
  analysis_counts: "Chọn hai job có bảng đếm lỗi đầy đủ trước khi yêu cầu Qwen phân tích.",
  analysis_data: "Chọn hai job có GT, cùng số ảnh đánh giá và không có ảnh lỗi.",
  analysis_matrix: "Kiểm tra Confusion Matrix của cả hai job và đối chiếu danh sách lớp.",
  convert_failed: "Kiểm tra định dạng nhãn và đường dẫn ảnh trong bộ GT trước khi tải lại.",
  dataset_mismatch: "Chọn cùng bộ ảnh, GT và phiên bản dữ liệu cho các lượt cần so sánh.",
  invalid_archive: "Kiểm tra ZIP có mở được và chứa đúng tệp cần tải.",
  invalid_kind: "Chọn đúng loại dữ liệu ảnh hoặc nhãn chuẩn trước khi tải.",
  invalid_params: "Kiểm tra các trường được báo lỗi. Với API, thử kiểm tra kết nối trong Thư viện.",
  invalid_request: "Đối chiếu lựa chọn với thông báo trên rồi gửi lại.",
  invalid_type: "Kiểm tra định dạng tệp theo yêu cầu của ô tải lên.",
  job_changed: "Làm mới lịch sử và kiểm tra lại job trước khi thao tác.",
  local_only: "Xem log riêng của job trong Benchmark hoặc nhờ người vận hành xem log máy chủ.",
  managed_endpoint: "Chỉ sửa hoặc xóa API đăng ký trên web còn được cấp phép. Với cấu hình riêng, liên hệ quản trị viên.",
  manager_config: "Nhờ người vận hành kiểm tra địa chỉ và cổng Image Manager.",
  model_not_found: "Mở Thư viện, kiểm tra model còn tồn tại và chọn lại trong Benchmark.",
  no_valid_files: "Kiểm tra phần mở rộng và nội dung tệp trong thư mục hoặc ZIP.",
  not_found: "Làm mới danh sách và chọn lại mục còn tồn tại.",
  same_job: "Chọn hai job khác nhau để so sánh.",
  unknown_image: "Làm mới lịch sử Docker Images và chọn đúng phiên bản.",
  sandbox_failed: "Xem log job để kiểm tra worker và tài nguyên đang dùng.",
  preview_failed: "Thử mở ảnh khác, sau đó kiểm tra ảnh nguồn và kết quả của job.",
  api_not_approved: "Đối chiếu URL gốc với quản trị viên. Bỏ /predict và kiểm tra đúng giao thức, cổng, đường dẫn.",
  external_consent: "Chọn lại dịch vụ rồi xác nhận gửi bộ ảnh khi chạy Benchmark.",
  model_changed: "Tải lại danh sách, chọn lại phiên bản model và kiểm tra mapping.",
  image_unavailable: "Mở Docker Images để kiểm tra trạng thái. Chọn mẫu Sẵn sàng.",
  unauthorized: "Bấm Đổi khóa và nhập lại khóa đúng vai trò. Benchmark chỉ nhận khóa người gửi.",
  manager_error: "Làm mới lịch sử để kiểm tra trạng thái, phiên bản và báo cáo trước khi gửi lại.",
  manager_unavailable: "Kiểm tra trạng thái Image Manager trên máy chủ rồi làm mới danh sách.",
  simulation_disabled: "Nhờ người vận hành bật Image Manager trước khi dùng Docker Images.",
  simulation_config: "Nhờ quản trị viên kiểm tra cấu hình ba khóa riêng của Image Manager.",
  invalid_size: "Chọn tệp TAR không nén, có dữ liệu và tối đa 16 MiB.",
  sandbox_unavailable: "Kiểm tra trạng thái worker ở thanh trên cùng rồi thử lại khi đã kết nối.",
  network_error: "Kiểm tra kết nối. Làm mới danh sách để tránh gửi trùng nếu máy chủ đã nhận yêu cầu.",
  analysis_clean: "Chọn model còn lỗi làm đối tượng phân tích hoặc xem bảng chỉ số.",
  analysis_busy: "Chờ Qwen xử lý xong cặp hiện tại rồi thử lại.",
  analysis_offline: "Kiểm tra dịch vụ Qwen. Bạn vẫn có thể đọc và xuất bảng số liệu.",
  analysis_invalid: "Phản hồi chưa qua kiểm tra. Dùng bảng so sánh để đối chiếu.",
  images_required:
    'GT định dạng này cần bộ ảnh. Dùng "Kèm GT" hoặc liên kết GT với bộ ảnh.',
  invalid_gt: "Kiểm tra định dạng GT và tên ảnh. Với COCO, chọn đúng một tệp JSON.",
  too_many_files: "Tối đa 5000 file và 2GB mỗi lần. Chia nhỏ dữ liệu.",
  too_large: "Tối đa 5000 file và 2GB mỗi lần. Chia nhỏ dữ liệu.",
  already_linked: "Bộ này đã có liên kết. Chọn bộ chưa liên kết.",
  upload_in_use: "Đang có job dùng. Hủy job rồi thử lại.",
  model_in_use: "Đang có job dùng. Hủy job rồi thử lại.",
  model_exists: "Với API, bấm Kiểm tra kết nối ở danh sách đã đăng ký. Với file, chọn tên khác.",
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
  title: string;
  steps: string[];
  example: string;
}

export const PAGE_GUIDES: Record<
  "overview" | "library" | "models" | "api" | "docker" | "benchmark" | "workspace" | "reports" | "jobs" | "logs" | "docs",
  PageGuideEntry
> = {
  overview: {
    title: "Tổng quan",
    steps: ["Mở Thư viện để tải ảnh và chọn nguồn dự đoán.", "Chọn Benchmark mới để chạy. Mở Duyệt nhãn từ kết quả gần đây."],
    example: "Tìm các lần chạy cũ trong Báo cáo → Lịch sử job.",
  },
  library: {
    title: "Ảnh và nhãn",
    steps: ["Tải ảnh riêng hoặc ZIP ảnh. Bật Kèm GT nếu đã có nhãn chuẩn.", "Khi bật Kèm GT, chọn ZIP ảnh và ZIP nhãn rồi bấm Tải lên.", "Chọn ID bộ ảnh để kiểm tra tệp và GT đã liên kết."],
    example: "Với YOLO, sample.png đi cùng sample.txt và classes.txt. Thiếu GT thì vẫn duyệt được dự đoán.",
  },
  models: {
    title: "Mô hình",
    steps: ["Chọn checkpoint .pt, .onnx hoặc ZIP dự đoán rồi tải lên.", "Ở Benchmark, chọn runner phù hợp với kiến trúc và đối chiếu lớp với GT."],
    example: "Nếu đã có dịch vụ HTTP, mở Custom API. Nếu có image trên Registry, mở Docker Images.",
  },
  api: {
    title: "Custom API",
    steps: ["Nếu model đã có trong danh sách, bấm Kiểm tra kết nối. Demo nhận HTTPS công khai hoặc URL đã duyệt. Chế độ thường chỉ nhận URL đã duyệt.", "Bấm Kiểm tra và thêm. Worker kiểm tra /health và đọc /classes trước khi lưu vào thư viện chung.", "Đối chiếu tên lớp, mở Benchmark và thử một ảnh được phép chia sẻ để xác minh /predict.", "Chọn Sửa API rồi Kiểm tra và lưu để đổi tên hoặc URL. Xóa API gỡ kết nối chung khi không có job sử dụng."],
    example: "Khi worker chạy trong Docker, 127.0.0.1 thuộc mạng của worker. Nếu kết nối lỗi, nhờ quản trị viên kiểm tra URL và token từ worker.",
  },
  docker: {
    title: "Docker Images",
    steps: ["Chọn Docker Registry, nhập tên, phiên bản và image reference.", "Bấm Tải và kiểm tra. Xem kết quả pull, kiến trúc và Image ID.", "Chỉ image tin cậy mới được thử. Đọc báo cáo trước khi duyệt.", "Mở Benchmark khi Sẵn sàng. Người gửi có thể Sửa image rồi kiểm tra và duyệt lại. Người duyệt thu hồi bản Sẵn sàng trước khi sửa hoặc chọn Xóa image khi không bận. Demo gộp hai vai trò."],
    example: "Dùng docker.io/nhom/model:v1 hoặc ghcr.io/nhom/model:v1. Cần image tương thích M25. Trong chế độ mô phỏng chỉ có mẫu nội bộ.",
  },
  docs: {
    title: "Tài liệu",
    steps: ["Chọn một bước trên sơ đồ ở bất kỳ tab nào để xem cách xử lý và kết quả. Dùng Liên kết trực tiếp để chuyển qua các bước liền kề."],
    example: "Mở Docker Registry để xem định dạng image và lý do bị từ chối.",
  },
  logs: {
    title: "Nhật ký hệ thống",
    steps: ["Chọn file, lọc mức lỗi và nguồn phát.", "Dùng ID job làm từ khóa. Bỏ bớt bộ lọc nếu chưa thấy kết quả."],
    example: "Nếu không có quyền đọc log máy chủ, mở log của job trong Benchmark. Không chia sẻ khóa hoặc token.",
  },
  jobs: {
    title: "Lịch sử job",
    steps: ["Lọc các job hoàn tất và chọn ít nhất hai job để so sánh.", "Kiểm tra cùng bộ ảnh, GT và ngưỡng. Chọn mốc trước khi đọc chênh lệch."],
    example: "Nếu dữ liệu đã thay đổi, chạy lại các model trên cùng phiên bản dữ liệu.",
  },
  benchmark: {
    title: "Benchmark",
    steps: [
      "Chọn series hoặc chạy lẻ.",
      "Chọn bộ ảnh. Thêm GT để tính mAP, Precision và Recall.",
      "Chọn 1–8 model, runner từng slot và kiểm tra mapping GT.",
      "Docker chỉ cần khóa người gửi ở chế độ thường. Với API, kiểm tra nơi nhận ảnh. Bấm Chạy benchmark và theo dõi đến khi hoàn tất.",
    ],
    example: "A = yolo26m.pt, B = rtdetr-l.pt",
  },
  workspace: {
    title: "Duyệt nhãn",
    steps: [
      "Chọn job đã xong.",
      "Chọn ảnh.",
      "Xem GT (nét đứt) và dự đoán.",
      "Accept/Reject, chỉnh box, tải .txt.",
    ],
    example: "Xuất từng ảnh đã chỉnh trước khi đổi job, chuyển trang hoặc tải lại. Bản chỉnh sửa chỉ giữ trong phiên đang mở.",
  },
  reports: {
    title: "Báo cáo theo Series",
    steps: [
      "Chọn Series và các lượt cần đối chiếu. So cùng vị trí model giữa các lượt.",
      "Chọn lượt mốc, xem thay đổi từng chỉ số và tải CSV.",
    ],
    example: "So lượt 3 với lượt 1 để xem thay đổi tổng thể hoặc với lượt 2 để xem thay đổi gần nhất.",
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
    detail: "Tải ảnh ở Thư viện. Thêm GT nếu cần đánh giá chất lượng.",
    example: "200 ảnh BDD100K + nhãn.",
    link: "/library",
  },
  {
    label: "Model",
    detail: "Chọn checkpoint, ZIP dự đoán, Custom API hoặc Docker Image đã duyệt.",
    example: "yolo26m.pt, rtdetr-l.pt.",
    link: "/library",
  },
  {
    label: "Chạy lượt 1",
    detail: "Nhiều model (A–H) trên cùng dữ liệu, xem so sánh.",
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
