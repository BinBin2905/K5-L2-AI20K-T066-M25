# Refactor Changes Log — Pre-label Pipeline

> [Runner 2D](RUNNERS.md) · ONNX hỗ trợ CUDA, tự chuyển CPU khi thiết bị không khả dụng. Đã đối chứng YOLO26x trong TEST_PIPELINE.md. Tách inference sang script/runners.py. Pipeline giữ export, preview, metrics và mapping. Summary bổ sung runner, requested_device, actual_device, fallback, cache_hit, runner_load_ms.


Lịch sử thay đổi pipeline metrics, bộ lọc class và tích hợp Benchmark. Xem phần cập nhật gần nhất ở cuối file.

---

## 1. TL;DR

Refactor gồm **3 đợt**:

| Đợt                                     | Phạm vi                                  | Mục đích                                                                                     |
| --------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------------------- |
| **Đợt 1 — Refactor metrics & pipeline** | 8/9 file + tests                         | Metrics đầy đủ COCO, zip-slip protection, safe JSON, sửa dead code, convert một chiều → YOLO |
| **Đợt 2 — Class filter**                | `config.py`, `main.py`, `pipeline.py`    | Lọc class prelabel + GT + metric theo `--classes`; xuất `class_resolution.json`              |
| **Đợt 3 — Benchmark Workflow**          | `config.py`, `metrics.py`, `pipeline.py` | Hỗ trợ Series (nhiều lượt), Snapshot, AP50/75, bật lại Confusion Matrix, bắt cờ Cancelled.   |

Giao diện Python chính giữ `PreLabelPipeline(cfg).prepare()/.run()` và tên ba file báo cáo JSON. Vị trí artifact hiện hành nằm trong [PIPELINE_SCRIPTS_v2.md](PIPELINE_SCRIPTS_v2.md).

---

## 2. Thay đổi theo file (Cập nhật Đợt 3)

### `config.py` — Cập nhật

- **Thêm field**: `per_class_ap50_75: bool = True` (bật/tắt tính AP50/75 cho từng class).

### `metrics.py` — Cập nhật

- **Thêm tham số**: `compute_map(..., per_class_ap50_75: bool = True)`.
- **Thêm logic**: Chạy thêm 2 instance `MeanAveragePrecision` với `iou_thresholds=[0.5]` và `[0.75]` để tính `AP50` và `AP75` cho từng class. Trả về dict `AP50_per_class`, `AP75_per_class`.
- **Cập nhật `per_class_block`**: Nhận thêm `ap50_by_name`, `ap75_by_name` và gắn vào kết quả trả về.
- **Bật lại `confusion_matrix`**: Hàm `confusion_matrix_block` được gọi trong pipeline, dữ liệu trả về gồm `labels`, `matrix`, `bg_index`.

### `pipeline.py` — Cập nhật

- **Thêm biến**: `self._cancelled = False` trong `__init__`.
- **Sửa `run()`**: Khi `cancel_event.is_set()`, gán `self._cancelled = True` và break loop.
- **Sửa `_build_summary()`**:
  - Gọi `compute_map` với `per_class_ap50_75=getattr(self.cfg, 'per_class_ap50_75', True)`.
  - Gắn thêm các key vào `summary.json`: `"cancelled": bool(self._cancelled)`, `"evaluated_classes": target_names_export`, `"evaluated_class_ids": export_class_ids`.
  - Bật lại `confusion_matrix` trong dict trả về.
  - Tự động ghi đè `"gt_geometry": ["rectangle"]` (hoặc giá trị tương ứng từ config).
  - Thêm assert kiểm tra tổng các phần tử trong `confusion_matrix` khớp với `num_gt + num_pred` từ `detection_counts`.

---

_(Các phần từ mục 3 trở đi giữ nguyên)_

--------ĐỢT 2----------

### `metrics.py` — REWRITE hoàn toàn

**Xóa**:

- `compute_latency_ms` — thay bằng `latency_stats` (đo từ `result.speed`)
- `compute_correction_rate` — thay bằng `correction_block` (định nghĩa mới: `total_ops / num_gt`)
- `_normalize_to_list` — torchmetrics đã ổn định từ 1.1

**Thêm**:

| Hàm                                         | Vai trò                                                                                                            |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `match_image(preds, gts, iou_threshold)`    | Ghép box 5 nhóm: `tp`, `misclassified`, `mislocalized`, `fp`, `fn`. Constant `LOC_IOU_MIN=0.1`                     |
| `aggregate_matches(matches)`                | Tổng hợp match trên toàn tập                                                                                       |
| `detection_counts(agg, num_gt, num_pred)`   | `{precision, recall, f1}` + đếm 5 nhóm                                                                             |
| `correction_block(...)`                     | `{rate, ops:{class_fix, box_fix, delete, add}, rate_pred_based, images_needing_correction, image_correction_rate}` |
| `confusion_matrix_block(...)`               | Ma trận N+1 × N+1 (hàng=GT, cột=pred, +background)                                                                 |
| `per_class_block(...)`                      | TP/FP/FN + precision/recall/f1 + AP mỗi class                                                                      |
| `image_level_block(...)`                    | Ảnh có GT/dự đoán → tp/fp/fn/tn                                                                                    |
| `threshold_sweep_block(...)`                | Sweep conf 0.1→0.9, trả thêm `best_f1_conf`                                                                        |
| `latency_stats(samples, warmup, eval_conf)` | mean/median/p95/min/max/fps + stages_ms (preprocess/inference/postprocess)                                         |
| `environment_block()`                       | GPU name, torch, ultralytics, python versions                                                                      |

**`compute_map` giờ trả đầy đủ**: `mAP, mAP_50, mAP_75, mAP_small, mAP_medium, mAP_large, AR_1, AR_10, AR_100, AP_per_class`. Dùng `class_metrics=True` (torchmetrics ≥ 1.1).

**Đổi nguồn latency**: từ `wall_clock / n_images` → `result.speed` của Ultralytics (chỉ tính preprocess + inference + postprocess, không tính đọc ảnh / ghi file).

### `pipeline.py` — major refactor

**Thêm**:

| Thành phần                          | Chi tiết                                                          |
| ----------------------------------- | ----------------------------------------------------------------- |
| `self.counters`                     | `{processed, failed, missing_gt}` — backend đọc realtime          |
| `self.device`                       | Device thực tế sau fallback CPU                                   |
| `run(progress_cb, cancel_event)`    | Callback sau mỗi ảnh + threading.Event để cancel graceful         |
| `_resolve_target_classes()`         | Đợt 2: xác định class set từ `--classes` (hoặc tất cả)            |
| `_scan_gt_classes()`                | Đợt 2: quét YOLO .txt thật để tìm `valid_class_ids` = GT ∩ target |
| `_class_mask()`, `_slice()` helpers | Filter Tensor theo mask                                           |
| `WARMUP_IMAGES = 3`                 | Loại 3 ảnh đầu khỏi thống kê latency                              |

**Sửa**:

| Trước                                           | Sau                                                                       |
| ----------------------------------------------- | ------------------------------------------------------------------------- |
| `_infer(conf=conf_threshold)`                   | `_infer(conf=eval_conf=0.001)` — mAP đúng chuẩn COCO                      |
| Prelabel = mọi prediction                       | Prelabel = preds có class ∈ `target_class_ids` và `conf ≥ conf_threshold` |
| GT = mọi box map được                           | GT = box có class ∈ `target_class_ids` (lọc `--classes`)                  |
| Metric = mọi pred + GT                          | Metric = preds + GT có class ∈ `valid_class_ids` (GT ∩ target)            |
| `_save_preview` dùng `_CLASS_PALETTE[id % len]` | Dùng `utils.color_for(name)` — thống nhất với preview_gt                  |
| `latency_ms = wall_clock / n_processed`         | `latency_ms = latency.mean_ms` (từ result.speed)                          |

**Xóa**:

- `_load_yolo_gt()` — dead code, 0 caller
- `_safe_imread/_safe_imwrite` — chuyển sang `utils.py`
- `_CLASS_PALETTE` — chuyển sang `utils.color_for`

**Output mới**:

- `class_resolution.json` (Đợt 2) trong `<model>_output/` — chi tiết class resolution
- `report.json.per_image` **đổi từ dict song song → LIST các dict** (backend đọc theo list)

### `config.py`

**Thêm field**:

- `eval_conf: float = 0.001` — ngưỡng inference cho mAP
- `categories: Optional[list[str]] = None` — thứ tự class cho convert
- `classes: Optional[list[str]] = None` — (Đợt 2) class filter

**Giữ nguyên**: `map_backend`, `batch_size` (backend có thể đang truyền, không dùng ở pipeline).

### `main.py`

**Thêm flag**:

- `--eval-conf` (default `0.001`)
- `--categories` (default None)
- `--classes` (Đợt 2) — class filter

**Sửa**:

- `--ann-format` choices từ `["yolo", "coco", "voc"]` → `["yolo", "coco", "voc", "supervisely", "datasetninja"]` — fix bug chặn lệnh user
- Xóa `from html import parser` (unused, gây lỗi import)

**Giữ nguyên**: `--map-backend`, `--batch-size` (backend có thể đang truyền).

### `convert.py` — REWRITE một chiều

**Xóa**:

- `save_coco`, `save_voc`, `save_supervisely` — brief chỉ cần convert → YOLO
- `verify_alignment`, `verify_gt_filenames` — không caller
- `_polygon_area` — chỉ dùng trong `save_supervisely` (đã xóa)
- Param `image_root_in_filename` của `save_yolo` — 0 caller
- Flags `--output-format`, `--split` — chỉ phục vụ format khác

**Thêm**:

- `convert_to_yolo(gt_path, ann_format, images_dir, output_dir, categories, geometry_filter, classes_file) -> dict` — public API, được pipeline gọi 1 lần trong `prepare()`
- Đọc size ảnh qua **PIL header** (lazy) nếu có, fallback `cv2.imread`

**Hành vi mới**: mọi format đều về YOLO `.txt` + `classes.txt`. Class order: Supervisely/VOC = sort theo tên; COCO = theo `category_id`; hoặc theo `--categories` nếu có.

### `utils.py` — gom logic trùng lặp

**Thêm**:

| Hàm                                           | Vai trò                                                    |
| --------------------------------------------- | ---------------------------------------------------------- |
| `safe_extract_zip(zip_path, extract_to)`      | Chống zip-slip (validate từng entry)                       |
| `_sanitize(obj)`                              | Recursive NaN/Inf → None                                   |
| `write_json`                                  | Dùng `_sanitize` + `allow_nan=False` → JSON luôn hợp lệ    |
| `safe_imread`, `safe_imwrite`                 | Xử lý path Unicode Windows                                 |
| `color_for(name, cache)`                      | Màu cố định theo tên class (dùng chung pipeline + preview) |
| `draw_box(img, x1, y1, x2, y2, color, label)` | Vẽ box + label chuẩn (dùng chung)                          |
| `parse_yolo_txt(path)`                        | Parse `.txt` YOLO → list tuple                             |
| `read_classes_txt(path)`                      | Đọc classes.txt                                            |
| `find_gt_yolo`, `find_prelabel`               | Resolver path ảnh → file .txt                              |
| `collect_yolo_side(...)`                      | Đọc 1 ảnh + file .txt → list (name, bbox_pixel)            |

**Thay đổi**: `resolve_input` dùng `safe_extract_zip` (trước đây `extractall` → lỗ hổng zip-slip).

### `gt_loader.py`

**Thêm**: `map_classes_to_model(gt_names, model_names, explicit_map) -> dict[int, int]` — hàm DUY NHẤT map gt class idx → model class id. Ưu tiên `explicit_map`, sau đó case-insensitive match với `model.names`.

**Giữ**: 4 loader (`YoloGtLoader`, `CocoGtLoader`, `VocGtLoader`, `SuperviselyGtLoader`) — backend có thể import trực tiếp. Pipeline hiện chỉ dùng `YoloGtLoader` sau khi convert.

**Sửa**: `SuperviselyGtLoader.scan_class_titles()` dùng `rglob("*.json")` thay `glob` — hỗ trợ subdir.

### `preview_gt.py` — đơn giản hóa

**Xóa**:

- `load_gt_rectangles` (parse Supervisely) — convert đã lo
- `find_gt_for_image`, `find_prelabel_for_image` — chuyển sang `utils`
- `load_yolo_prelabels`, `load_class_names` — chuyển sang `utils`

**Thay đổi**: đọc GT từ **folder YOLO .txt + classes.txt**, không parse Supervisely. `--gt` giờ là folder YOLO (output của `convert.py` hoặc output trực tiếp từ `<output>/gt_yolo/`).

### `install_torch.py` — KHÔNG đổi

### `tests/test_metrics.py` — NEW

11 test pytest cho `match_image` + aggregates: perfect, wrong class, mislocalized, fp/fn, empty GT, empty pred, identity check, confusion matrix row/col sums, image-level, aggregate consistency.

---

## 3. `summary.json` — key cũ và mới

### Key cũ (giữ nguyên)

`model`, `framework`, `total_images`, `processed_images`, `failed_images`, `evaluated_images`, `missing_gt_images`, `mAP`, `mAP_50`, `mAP_75`, `mAP_primary_metric`, `mAP_iou_thresholds`, `AP_per_class`, `latency_ms`, `correction_rate`, `total_time_sec`, `gt_geometry`, `gt_stats`.

### Key mới (thêm)

| Key                                    | Nguồn | Ý nghĩa                                                                              |
| -------------------------------------- | ----- | ------------------------------------------------------------------------------------ |
| `device`                               | Đợt 1 | `"cuda"` / `"cpu"` (sau fallback)                                                    |
| `ignored_predictions`                  | Đợt 1 | Preds có class ∈ `--classes` nhưng không có GT                                       |
| `filtered_by_user`                     | Đợt 2 | Preds bị loại vì class ∉ `--classes`                                                 |
| `target_classes`                       | Đợt 2 | Tên class sẽ đánh giá                                                                |
| `target_class_ids`                     | Đợt 2 | ID model tương ứng                                                                   |
| `missing_classes_in_model`             | Đợt 2 | Class user khai báo nhưng model không có                                             |
| `mAP_small`, `mAP_medium`, `mAP_large` | Đợt 1 | COCO size bins                                                                       |
| `AR_1`, `AR_10`, `AR_100`              | Đợt 1 | Average Recall                                                                       |
| `detection_counts`                     | Đợt 1 | `{num_gt, num_pred, tp, misclassified, mislocalized, fp, fn, precision, recall, f1}` |
| `correction`                           | Đợt 1 | `{rate, ops, rate_pred_based, images_needing_correction, image_correction_rate}`     |
| `confusion_matrix`                     | Đợt 1 | `{labels, matrix, bg_index}`                                                         |
| `per_class`                            | Đợt 1 | Per-class stats + AP                                                                 |
| `image_level`                          | Đợt 1 | `{tp, fn, fp, tn}`                                                                   |
| `threshold_sweep`                      | Đợt 1 | List sweep theo conf                                                                 |
| `best_f1_conf`                         | Đợt 1 | Conf có F1 cao nhất                                                                  |
| `latency`                              | Đợt 1 | `{mean_ms, median_ms, p95_ms, ..., stages_ms}`                                       |
| `environment`                          | Đợt 1 | Versions + GPU name                                                                  |

### Key ĐỔI NGHĨA

| Key                     | Trước                    | Sau                                                                                                                   |
| ----------------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `correction_rate`       | `1 − tp/num_pred`        | **`correction.rate` = `total_ops / num_gt`** (có thể > 1). Định nghĩa cũ = `correction.rate_pred_based`               |
| `latency_ms`            | Wall-clock / n_processed | Mean(preprocess + inference + postprocess) từ `result.speed`                                                          |
| `AP_per_class`          | `float`                  | `float \| null` (null thay `-1` khi không có GT)                                                                      |
| `report.json.per_image` | Dict song song           | **List** dict `{file, status, num_gt, num_pred, tp, misclassified, mislocalized, fp, fn, correction_ops, latency_ms}` |

⚠️ **Backend cần update**:

- Nếu hiển thị `correction_rate` theo nghĩa "1 − tp/num_pred", dùng `summary["correction"]["rate_pred_based"]` thay vì `summary["correction_rate"]`.
- Nếu đọc `report.json.per_image` như dict, đổi sang iterate list.

---

## 4. Output mới

### `<output>/<model>_output/class_resolution.json` (Đợt 2)

```json
{
  "mode": "all" | "selected",
  "model_classes": {"0": "person", "2": "car", ...},
  "declared_classes": ["car", "truck", "pedestrian"],
  "resolved_by_name": {"car": 2, "truck": 7},
  "resolved_by_id": {"2": "car", "7": "truck"},
  "target_class_ids": [2, 7],
  "target_class_names": ["car", "truck"],
  "missing_in_model": ["pedestrian"]
}
```

## 5. Tích hợp API và giao diện — 2026-12-10 đến 2026-12-11

| Phạm vi | Thay đổi | Kiểm chứng |
| --- | --- | --- |
| GT và pipeline | GT phải liên kết bộ ảnh. Mặc định tự nhận diện định dạng nguồn và chuẩn hóa vào `gt_yolo/`, chỉ giữ đầu ra sau khi convert. Job đọc đường dẫn thư mục GT; `classes.txt` cung cấp tên lớp. `per_image.file` dùng đường dẫn tương đối và ảnh preview giữ tên lớp cùng điểm dự đoán. | Bốn test upload và chín test metrics đạt. Workspace hiển thị được preview và canvas. |
| Upload | Route multipart dùng giới hạn 5.000 file mỗi bộ theo thiết lập mặc định. ZIP được mở từ file tạm của parser. Log có thời gian nhận/parse và các pha xử lý được đo. UI dùng chung thành phần chọn file, gửi, xử lý, hủy và thử lại. | Uvicorn localhost nhận 2.000 file lẻ với HTTP 200. Trình duyệt tải được cặp ZIP. Xem [số liệu trước/sau](../audit/UPLOAD_DIAGNOSIS.md). |
| Benchmark và Reports | Backend `series` là Benchmark trong UI; mỗi `round` có một `group_id` và một hoặc hai job theo slot. UI tự tải kết quả lượt chạy, dùng chung MetricTabs và đối chiếu hai lượt theo slot. | Hai lượt A+B chạy xong; UI hiển thị bốn kết quả và Δ do API trả. |
| Theo dõi và điều hướng | Benchmark chuyển sang Tiến trình sau khi gửi, khôi phục nhóm bằng `?group=` và hiển thị trạng thái robot. Sidebar có bốn vị trí, lưu trạng thái thu gọn. Charts và canvas phản hồi theo vùng nội dung. | Job CPU chạy từ UI, tải lại khôi phục nhóm; kiểm tra bố cục ở 1280, 1024, 768 và 600 px. |

Tài liệu sử dụng nằm ở [FRONTEND.md](FRONTEND.md), [BACKEND.md](BACKEND.md) và [PIPELINE_SCRIPTS_v2.md](PIPELINE_SCRIPTS_v2.md). [Bảng nghiệm thu](../audit/CHANGES.md) tách các mục đã chạy và chưa chạy. [Đề xuất API](../audit/API_PROPOSALS.md) ghi các phần đang chờ duyệt về `class_map` và Δ bổ sung.

## 6. Workspace, khôi phục tiến độ và event

- Workspace tô theo ID Series, dùng một hàm cập nhật tọa độ chung cho kéo và resize khung dự đoán. Hộp thay đổi được giới hạn theo ảnh và xuất cùng định dạng YOLO hiện có.
- Benchmark lưu `group_id` gần nhất để mở lại job. Cổng SSE dùng chung thay polling riêng của robot. Polling chi tiết trong tab Tiến trình vẫn đọc trạng thái job để khôi phục màn hình.
- Thông báo upload và job cập nhật theo ID. Backend ghi lúc đổi trạng thái, UI dùng số liệu đã đo khi có và dùng spinner trong pha chưa biết tiến độ.

## Cập nhật workflow 12/12/2026

01–04 sửa thống kê thiếu GT, kiểm tra phiên bản, metadata model và ngưỡng. 05–07 cảnh báo mapping, thống nhất trạng thái round và bảo toàn GT ID. 08–10 tái sử dụng metadata, thử lại GPU và giới hạn thời gian giao tiếp Docker. 11–13 thống nhất P95, thời gian predict và hoàn tác khi ghi nhóm lỗi. 14–15 dùng chung gợi ý mapping Unicode và registry runner. Xem [kiểm thử](TEST_PIPELINE.md).
