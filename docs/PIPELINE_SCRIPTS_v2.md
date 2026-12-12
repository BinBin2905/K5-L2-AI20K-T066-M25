# Pipeline scripts v2 — M25

> [Runner 2D](RUNNERS.md) · Khi có GT, --classes chọn tên hoặc ID GT. Không GT giữ lớp model. Xem mục 14 và kết quả đối chứng.


Tài liệu hiện trạng pipeline pre-label/evaluation — dùng làm input cho thiết kế UI.

---

## 1. Tổng quan

Pipeline Python CLI nhận **model + folder ảnh + folder GT** → sinh label `.txt` YOLO, ảnh preview có box, và báo cáo chất lượng (mAP, correction rate, latency…). Hỗ trợ **YOLO** và **RT-DETR** qua Ultralytics. Class filter linh hoạt qua `--classes`.

**Entry point**: `python script/main.py ...`
**Backend FastAPI** import trực tiếp `PreLabelPipeline` — xem mục 5.

---

## 2. Cấu trúc project

```text
script/
├── main.py              # CLI entry point
├── pipeline.py          # PreLabelPipeline — orchestrator
├── config.py            # PipelineConfig dataclass
├── metrics.py           # mAP, match_image, correction, confusion, latency
├── utils.py             # Logger, I/O Unicode, zip-slip safe, draw, YOLO parse
├── gt_loader.py         # 4 loader + map_classes_to_model()
├── convert.py           # Convert mọi format → YOLO (1 chiều)
├── preview_gt.py        # Preview GT / side-by-side GT vs Prelabel
├── install_torch.py     # Auto install PyTorch (CUDA/CPU)
└── test/
    └── test_metrics.py
```

---

## 3. CLI — `main.py`

| Arg                    | Kiểu  | Default         | Ý nghĩa                                                                         |
| ---------------------- | ----- | --------------- | ------------------------------------------------------------------------------- |
| `--model`              | str   | **required**    | Tên/path model. Có `rtdetr` trong tên → load `RTDETR`, ngược lại `YOLO`         |
| `--input`              | Path  | **required**    | Folder ảnh hoặc file `.zip`                                                     |
| `--output`             | Path  | **required**    | Folder output gốc                                                               |
| `--gt`                 | Path  | None            | Folder GT (yolo/voc/supervisely) hoặc file COCO `.json`. Không có → mAP = null  |
| `--ann-format`         | enum  | `yolo`          | `yolo` / `coco` / `voc` / `supervisely` / `datasetninja`                        |
| `--gt-geometry`        | list  | `["rectangle"]` | Supervisely: geometry nào tính là GT (`rectangle`/`polygon`/`line`)             |
| **`--classes`**        | list  | None            | **Class filter**. Không truyền = mọi lớp GT hoặc model nếu thiếu GT. Có = chỉ các class liệt kê |
| `--class-map`          | Path  | None            | JSON `{gt_name: model_id}` — override auto-map                                  |
| `--categories`         | list  | None            | Thứ tự / danh sách class cho convert (thường dùng kèm `--classes`)              |
| `--skip-missing-gt`    | flag  | **on**          | Ảnh không có file GT → bỏ khỏi metric                                           |
| `--include-missing-gt` | flag  | —               | Ngược lại                                                                       |
| `--framework`          | enum  | `ultralytics`   | ultralytics, onnx, torchvision, custom |
| `--conf-threshold`     | float | 0.25            | Ngưỡng giữ prediction cho **prelabel + preview**                                |
| `--eval-conf`          | float | 0.001           | Ngưỡng inference cho **mAP** (COCO standard)                                    |
| `--iou-threshold`      | float | 0.7             | NMS IoU                                                                         |
| `--correction-iou`     | float | 0.5             | IoU ngưỡng coi prediction là TP                                                 |
| `--device`             | str   | `cuda`          | `cuda` / `cuda:0` / `cpu` / `mps`. Fallback CPU nếu CUDA không khả dụng         |
| `--map-backend`        | enum  | `torchmetrics`  | Kept for backend compat                                                         |
| `--batch-size`         | int   | 16              | Kept for backend compat                                                         |

**Ví dụ**:

```powershell
# Đánh giá tất cả class model
python script/main.py `
  --model yolov8n.pt --input ./images --gt ./gt `
  --ann-format supervisely --output ./run_all --device cuda

# Chỉ car + truck + pedestrian
python script/main.py `
  --model yolov8n.pt --input ./images --gt ./gt `
  --ann-format supervisely `
  --classes car truck pedestrian `
  --output ./run_car_truck
```

---

## 4. Luồng xử lý

```text
prepare():
  1. Check dependencies
  2. Tạo 3 thư mục output (prelabel / preview_label / output)
  3. resolve_input() — giải nén ZIP nếu cần (chống zip-slip)
  4. find_images() — list ảnh
  5. _load_model() — chọn runner, cache và thiết bị
  6. _resolve_target_classes() — chỉ dùng khi không có GT
  7. _load_or_convert_gt() — nếu ann_format != yolo → convert 1 lần vào <output>/gt_yolo/
  8. _scan_gt_classes() — quét GT thật, giao với target → valid_class_ids

run(progress_cb=None, cancel_event=None):
  for each image:
    ├─ infer(conf=eval_conf) → kiểm tra output → đổi model ID về GT ID nếu có GT
    ├─ lọc class ∈ target_class_ids + conf ≥ conf_threshold → prelabel + preview
    ├─ lọc class ∈ valid_class_ids → dùng cho metric
    ├─ load GT + lọc class ∈ target_class_ids
    ├─ nếu thiếu file GT → tăng missing_gt; bỏ qua khi gt_skip_missing=True
    ├─ match_image(preds_metric, target, correction_iou) → tp/mc/ml/fp/fn
    ├─ progress_cb(done, total) + log [PROGRESS]
    └─ lỗi ảnh → tiếp tục, lỗi runner → dừng job

  tính toán cuối:
    ├─ compute_map (trên preds @ eval_conf, chỉ class valid)
    ├─ match_image toàn tập → aggregate
    ├─ detection_counts, correction, confusion_matrix, per_class
    ├─ image_level, threshold_sweep, best_f1_conf
    ├─ latency_stats (result.speed, warmup 3 ảnh)
    └─ environment
  ghi: summary.json, report.json, error_report.json
```

### Class resolution (`class_resolution.json`)

| Input                                                    | Cách resolve                                                  |
| -------------------------------------------------------- | ------------------------------------------------------------- |
| Không `--classes`                                        | Toàn bộ lớp GT nếu có GT, còn lại dùng lớp model → `mode: "all"`                         |
| `--classes car truck`                                    | Khớp tên GT hoặc tên model khi thiếu GT → `mode: "selected"` |
| `--classes pedestrian` + `--class-map {"pedestrian": 0}` | Dùng map                                                      |
| `--classes 2 7`                                          | ID GT nếu có GT, còn lại là ID model                                       |
| Class khai báo không có trong model                      | Có GT thì yêu cầu mapping hoặc loại khỏi scope                  |

`valid_class_ids = class có GT thực tế ∩ target_class_ids` — metric chỉ tính trên tập này.

---

## 5. Public API cho Backend FastAPI

```python
import threading
from pathlib import Path

from script.config import PipelineConfig
from script.pipeline import PreLabelPipeline

cfg = PipelineConfig(
    model_path="yolov8n.pt",
    input_path=Path("./images"),
    output_dir=Path("./run"),
    gt_path=Path("./workspace/uploads/<gt_id>/gt_yolo"),
    ann_format="yolo",
    classes=["car", "truck"],       # optional
    device="cuda",
)
pipe = PreLabelPipeline(cfg)
pipe.prepare()

# Callback + cancel
summary = pipe.run(
    progress_cb=lambda done, total: print(f"{done}/{total}"),
    cancel_event=threading.Event(),   # set() để dừng graceful
)

# Backend có thể đọc realtime
pipe.counters   # {"processed": int, "failed": int, "missing_gt": int}
pipe.device     # "cuda" hoặc "cpu" (sau fallback)
```

**Backend cần biết**:

- `PipelineConfig` — chỉ thêm field có default, **không đổi tên** field cũ.
- `PreLabelPipeline(cfg).prepare()/.run()` — signature giữ nguyên.
- `run()` trả `dict` = toàn bộ `summary.json`.
- Ba báo cáo JSON ghi trực tiếp vào `output_dir`. `class_resolution.json` ghi vào `<model_stem>_output/`.
- Format log: `[INFO]` / `[OK]` / `[WARNING]` / `[ERROR]` / `[PROGRESS]`.

---

## 6. Output artifacts

```text
<output>/
├── <model>_prelabel/                    # .txt YOLO — chỉ class user chọn
├── <model>_preview_label/               # ảnh vẽ box + name + score
├── summary.json
├── report.json                          # per_image.file tương đối dưới image root
├── error_report.json
├── <model>_output/
│   └── class_resolution.json
├── <model>_pipeline.log
└── gt_yolo/                             # chỉ khi pipeline tự chuyển đổi GT
```

### `summary.json` schema

```json
{
  "model": "yolov8n.pt",
  "framework": "ultralytics",
  "device": "cuda",
  "total_images": 1000,
  "processed_images": 998,
  "failed_images": 2,
  "evaluated_images": 950,
  "missing_gt_images": 48,
  "ignored_predictions": 0,
  "filtered_by_user": 1523,
  "target_classes": ["car", "truck"],
  "target_class_ids": [2, 7],
  "missing_classes_in_model": ["pedestrian"],

  "mAP": 0.3421,
  "mAP_50": 0.5218,
  "mAP_75": 0.3612,
  "mAP_small": 0.1254,
  "mAP_medium": 0.3847,
  "mAP_large": 0.5123,
  "AR_1": 0.2015,
  "AR_10": 0.4532,
  "AR_100": 0.4618,
  "mAP_primary_metric": "mAP@0.5:0.95",
  "mAP_iou_thresholds": [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95],
  "AP_per_class": { "car": 0.622, "truck": 0.385 },

  "latency_ms": 18.4,
  "total_time_sec": 183.7,
  "correction_rate": 0.5878,

  "detection_counts": {
    "num_gt": 7654,
    "num_pred": 8215,
    "tp": 5100,
    "misclassified": 340,
    "mislocalized": 850,
    "fp": 1925,
    "fn": 1364,
    "precision": 0.6208,
    "recall": 0.6663,
    "f1": 0.6428
  },
  "correction": {
    "rate": 0.5878,
    "ops": { "class_fix": 340, "box_fix": 850, "delete": 1925, "add": 1364 },
    "rate_pred_based": 0.3796,
    "images_needing_correction": 872,
    "image_correction_rate": 0.9179
  },
  "confusion_matrix": {
    "labels": ["car", "truck", "background"],
    "matrix": [
      [4000, 10, 900],
      [5, 90, 50],
      [1800, 25, 0]
    ],
    "bg_index": 2
  },
  "cancelled": false,
  "evaluated_classes": ["car", "truck"],
  "evaluated_class_ids": [2, 7],
  "per_class": {
    "car": {
      "num_gt": 4910,
      "num_pred": 5810,
      "tp": 4000,
      "fp": 1810,
      "fn": 910,
      "precision": 0.6884,
      "recall": 0.8147,
      "f1": 0.7459,
      "AP": 0.622,
      "AP50": 0.812,
      "AP75": 0.654
    },
    "truck": {
      "num_gt": 145,
      "num_pred": 145,
      "tp": 90,
      "fp": 55,
      "fn": 55,
      "precision": 0.6207,
      "recall": 0.6207,
      "f1": 0.6207,
      "AP": 0.385,
      "AP50": null,
      "AP75": null
    }
  },
  "image_level": { "tp": 850, "fn": 30, "fp": 60, "tn": 10 },
  "threshold_sweep": [
    {
      "conf": 0.1,
      "num_pred": 9000,
      "precision": 0.58,
      "recall": 0.72,
      "f1": 0.64,
      "correction_rate": 0.62
    },
    {
      "conf": 0.5,
      "num_pred": 4000,
      "precision": 0.78,
      "recall": 0.55,
      "f1": 0.64,
      "correction_rate": 0.32
    }
  ],
  "best_f1_conf": 0.5,

  "latency": {
    "mean_ms": 18.4,
    "median_ms": 18.0,
    "p95_ms": 24.5,
    "min_ms": 15.2,
    "max_ms": 45.1,
    "fps": 54.3,
    "stages_ms": { "preprocess": 2.1, "inference": 14.5, "postprocess": 1.8 },
    "num_samples": 995,
    "warmup_images": 3,
    "eval_conf": 0.001
  },
  "environment": {
    "gpu_name": "NVIDIA GeForce RTX 3050",
    "torch": "2.5.1+cu124",
    "ultralytics": "8.3.45",
    "python": "3.10.12"
  },
  "gt_geometry": ["rectangle"],
  "gt_stats": {
    "kept": 7654,
    "filtered_geometry": 12000,
    "degenerate": 0,
    "unknown_class": 15
  }
}
```

### `report.json` schema

```json
{
  "summary": { ...same as summary.json... },
  "per_image": [
    {"file": "img_001.jpg", "status": "ok",
     "num_gt": 5, "num_pred": 4,
     "tp": 4, "misclassified": 0, "mislocalized": 0,
     "fp": 0, "fn": 1, "correction_ops": 1, "latency_ms": 17.2},
    {"file": "img_002.jpg", "status": "missing_gt", "...": "..."},
    {"file": "img_003.jpg", "status": "failed", "error": "...", "...": "..."}
  ]
}
```

`per_image` là **LIST** (không phải dict).

### `error_report.json`

```json
{ "errors": [{ "file": "...", "error": "...", "traceback": "..." }] }
```

### `class_resolution.json`

```json
{
  "mode": "all" | "selected",
  "model_classes": {"0": "person", "2": "car", "7": "truck"},
  "declared_classes": ["car", "truck", "pedestrian"],
  "resolved_by_name": {"car": 2, "truck": 7},
  "resolved_by_id": {"2": "car", "7": "truck"},
  "target_class_ids": [2, 7],
  "target_class_names": ["car", "truck"],
  "missing_in_model": ["pedestrian"]
}
```

---

## 7. Metrics — định nghĩa

### Match box (per image)

Với mỗi prediction (xếp theo `conf` giảm dần):

1. **TP** — GT cùng class chưa ghép, `IoU ≥ correction_iou` (0.5) → ghép, khóa GT
2. **Misclassified** — GT khác class chưa ghép, `IoU ≥ correction_iou` → ghép (cần đổi class)
3. **Mislocalized** — GT cùng class chưa ghép, `0.1 ≤ IoU < correction_iou` → ghép (cần chỉnh box)
4. **FP** — prediction còn lại (cần xóa)
5. **FN** — GT chưa ghép (cần vẽ thêm)

Hằng đẳng thức: `num_pred = tp + misclassified + mislocalized + fp`, `num_gt = tp + misclassified + mislocalized + fn`.

### mAP (COCO standard)

`torchmetrics.MeanAveragePrecision(box_format="xyxy", iou_thresholds=[0.5..0.95], class_metrics=True)`.

- **mAP** = mAP@0.5:0.95 — trung bình AP trên 10 ngưỡng IoU
- **mAP_50** = @0.50 (VOC), **mAP_75** = @0.75
- **mAP_small/medium/large** — theo diện tích box
- **AP_per_class** — `null` nếu class không có GT (không tính vào trung bình)

### Correction rate (định nghĩa hiện tại)

```python
total_ops = misclassified + mislocalized + fp + fn
rate = total_ops / num_gt              # có thể > 1
ops  = {"class_fix": misclassified, "box_fix": mislocalized,
        "delete": fp, "add": fn}
rate_pred_based = (misclassified + mislocalized + fp) / num_pred   # định nghĩa cũ
```

- `summary.correction_rate` = `correction.rate` = số thao tác sửa / mỗi GT
- `summary.correction.rate_pred_based` = định nghĩa cũ (giữ để so sánh)

### Latency

Đo từ `result.speed` của Ultralytics (preprocess + inference + postprocess, đơn vị ms). Bỏ 3 ảnh warmup đầu.

### Image-level

Trên **ảnh có file GT**: `tp` = có GT + có pred, `fn` = có GT + 0 pred, `fp` = 0 GT + có pred, `tn` = 0 GT + 0 pred.

Ảnh **thiếu file GT** đếm riêng vào `missing_gt_images`, bị loại khỏi metric.

---

## 8. Error handling

| Tình huống                             | Hành vi                                                                         |
| -------------------------------------- | ------------------------------------------------------------------------------- |
| Thiếu package                          | `ImportError` rõ tên + lệnh cài                                                 |
| 1 ảnh lỗi                              | `[ERROR]` + traceback vào `error_report.json`, tiếp tục ảnh khác                |
| Ảnh không có file GT                   | `[WARNING]`, tăng `missing_gt_images`, bỏ khỏi metric (nếu `--skip-missing-gt`) |
| Class `--classes` không có trong model | `[WARNING]`, ghi vào `class_resolution.json.missing_in_model`                   |
| Class prelabel nhưng không có GT       | `[WARNING]` khi scan, AP của class đó = `null`                                  |
| `Ctrl+C` / `cancel_event.set()`        | Ghi báo cáo với dữ liệu đã xử lý                                                |
| Output đã tồn tại                      | `[WARNING]`, ghi đè                                                             |
| Path Unicode Windows                   | `imencode`/`imdecode`                                                           |
| CUDA không khả dụng                    | `[WARNING]`, fallback CPU                                                       |
| ZIP có entry độc hại                   | `ValueError` — từ chối giải nén                                                 |
| NaN/Inf trong metric                   | `write_json` tự convert → `null`                                                |

---

## 9. Model support

| Model              | Load qua             |
| ------------------ | -------------------- |
| YOLO (mọi version) | `ultralytics.YOLO`   |
| RT-DETR            | `ultralytics.RTDETR` |

Tự nhận diện qua `"rtdetr"` trong tên file. RT-DETR chậm hơn YOLO 2–4× nhưng dùng chung pipeline.

---

## 10. Convert & Preview — CLI phụ

### `convert.py` — convert mọi format → YOLO

```powershell
python script/convert.py `
  --source ./gt --source-format supervisely --images ./images `
  --output ./gt_yolo --categories car truck person
```

| Arg               | Ý nghĩa                                                  |
| ----------------- | -------------------------------------------------------- |
| `--source`        | Folder GT (hoặc file `.json` cho COCO)                   |
| `--source-format` | `supervisely` / `datasetninja` / `coco` / `yolo` / `voc` |
| `--images`        | Folder ảnh (bắt buộc trừ COCO)                           |
| `--output`        | Folder YOLO output                                       |
| `--categories`    | Thứ tự / danh sách class                                 |
| `--gt-geometry`   | `rectangle` / `polygon` / `line` (cho Supervisely)       |
| `--classes-file`  | `classes.txt` cho YOLO loader                            |

Output: `<output>/<rel_path>/<stem>.txt` + `<output>/classes.txt`.

### `preview_gt.py` — preview GT hoặc side-by-side

```powershell
# Chỉ GT
python script/preview_gt.py --gt ./gt_yolo --images ./images --output ./preview

# Side-by-side GT | Prelabel
python script/preview_gt.py --gt ./gt_yolo --images ./images `
  --preview-with-prelabel --prelabel ./run/yolov8n_prelabel `
  --class-names ./class_names.json --output ./preview_cmp
```

| Arg                       | Default  | Ý nghĩa                             |
| ------------------------- | -------- | ----------------------------------- |
| `--gt`                    | required | Folder YOLO `.txt` GT               |
| `--images`                | required | Folder ảnh gốc                      |
| `--output`                | required | Folder preview                      |
| `--preview-with-prelabel` | off      | Bật side-by-side                    |
| `--prelabel`              | None     | Folder `.txt` prelabel              |
| `--class-names`           | None     | JSON `{id: name}` cho prelabel side |
| `--no-header`             | off      | Tắt header                          |

Side-by-side: trái = GT, phải = Prelabel, separator trắng 4px, header đếm class từng bên.

### `install_torch.py` — auto install PyTorch

```powershell
python script/install_torch.py             # mặc định GPU
python script/install_torch.py --cpu       # ép CPU
python script/install_torch.py --dry-run   # in kế hoạch
```

- Mặc định chọn cu124 / cu121 / cu118 theo driver NVIDIA (đọc `nvidia-smi`)
- Fallback mirror `sonatype-nexus-community/pytorch-pypi` nếu server chính thức reset
- Verify: bắt buộc `+cu` trong `torch.__version__` + `torch.cuda.is_available() == True`

---

## 11. Tích hợp frontend

Xem [FRONTEND_DESIGN.md](FRONTEND_DESIGN.md).

## 12. GT chuẩn hóa và tích hợp Preview

- Khi chạy qua FastAPI, upload GT đã liên kết ảnh được chuẩn hóa bằng `script/convert.py` trước khi có job. Thư mục dữ liệu GT mới chỉ có `workspace/uploads/<gt_id>/gt_yolo/`. `JobService` truyền thư mục này vào `PipelineConfig.gt_path` với `ann_format="yolo"`. GT cũ nằm ở gốc upload vẫn được hỗ trợ. `classes.txt` chứa tên class, còn mỗi file TXT theo stem ảnh chứa box GT.
- Khi chạy CLI trực tiếp với format khác YOLO, pipeline tự convert sang `<output>/gt_yolo/`. Với GT YOLO đóng ZIP theo thư mục khác ảnh, converter thử đường dẫn tương đối, sau đó tên file, rồi tìm theo stem trong thư mục con nếu có đúng một kết quả.
- `report.json.per_image[].file`, prelabel và preview giữ đường dẫn tương đối từ image root. Ví dụ ảnh `sub/a.jpg` có nhãn `<model_stem>_prelabel/sub/a.txt` và preview `<model_stem>_preview_label/sub/a.jpg`. Nhãn dự đoán có năm cột `class cx cy w h`. Ảnh preview có box, tên class và confidence với hai chữ số thập phân. Workspace lấy ảnh đã vẽ qua API và có chế độ canvas để chỉnh nhãn.
- Job không có GT vẫn chạy prelabel và báo tiến độ ảnh đã xử lý. Các chỉ số cần GT như mAP và correction rate là `null`. Với job có GT, `confusion_matrix` và AP50/AP75 theo class xuất hiện khi có dữ liệu phù hợp. UI đọc các trường có dữ liệu để hiển thị các nhóm thông số.

### Tiến độ và thông báo qua API

Pipeline báo số ảnh đã xử lý và tổng số ảnh qua `progress_cb(done, total)`. `JobService` lưu ảnh chụp tiến độ theo nhịp hiện có, sau đó phát event `job:<job_id>` với trạng thái, % và ETA nếu đã đo được tốc độ. Trình duyệt có thể mở lại Benchmark và lấy trạng thái job từ API. Pipeline chạy CLI độc lập không mở luồng SSE.

## 13. Kiểm thử

Kịch bản, lệnh chạy, kết quả và lịch sử kiểm thử tập trung tại [TEST_PIPELINE.md](TEST_PIPELINE.md).

## 14. Runner và backlog

- Đã triển khai Ultralytics, ONNX Runtime cho YOLO26 raw 640, Faster R-CNN Torchvision, custom TorchScript. Xem [hợp đồng và flow](RUNNERS.md).
- Khi có GT, pipeline đọc classes.txt sau convert rồi gọi resolve_gt_mapping. Model ID được đổi về GT ID trước lọc ngưỡng, xuất nhãn, preview và metrics. Khi không có GT, pipeline gọi _resolve_target_classes theo model.
- ONNX ưu tiên CUDAExecutionProvider, kiểm tra provider thực tế. Ghi fallback CPU trong summary nếu thiếu GPU.
- Cache thuộc worker, một model tại một thời điểm. CLI load riêng. Thời gian load và trạng thái cache nằm trong summary. So sánh PT mặc định với PT padding vuông và ONNX tại [TEST_PIPELINE](TEST_PIPELINE.md).
- Phạm vi tiếp theo cần đối chứng riêng gồm ONNX dynamic, end-to-end/NMS nhúng, model có kiến trúc mới. Không tự đổi checkpoint khi thiết bị không dùng được.

## Cập nhật workflow 12/12/2026

Giữ nguyên thứ tự lớp GT khi chuyển đổi. --classes chỉ giới hạn phạm vi. Điều kiện chạy là 0 ≤ eval_conf ≤ conf_threshold ≤ 1. exported_predictions đếm box xuất ở ngưỡng pre-label. Không có GT vẫn có số box và latency, không suy ra mAP. Sau warmup, đo thời gian thực quanh predict cho mọi runner. P95 dùng phần tử thứ ceil(0,95 × N) trong dãy tăng dần, đếm từ 1. Stage thiếu số đo trả null. Không so trực tiếp latency này với số cũ chỉ đo inference nội bộ.
