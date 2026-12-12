# Pipeline Pre-label & Evaluation — Tổng hợp Scripts

> [Runner 2D](RUNNERS.md) · Hướng dẫn cũ về lớp model áp dụng khi không có GT. Với GT, phạm vi, ID xuất và metrics theo classes.txt.


## 1. Kiến trúc project

```text
script/
├── main.py              # Entry point CLI
├── pipeline.py          # Class PreLabelPipeline (orchestrator)
├── config.py            # Dataclass PipelineConfig
├── metrics.py           # mAP, AP per class, latency, correction rate
├── utils.py             # Logger, resolve_input, find_images, write_json
├── gt_loader.py         # 4 loader: YOLO, COCO, VOC, Supervisely
├── preview_gt.py        # Preview GT / side-by-side GT vs Prelabel
├── convert.py           # Convert annotation formats (COCO = chuẩn)
└── install_torch.py     # Auto install PyTorch (CUDA/CPU)
```

**Nhiệm vụ**: chạy model detection (YOLO/RT-DETR) trên folder ảnh → sinh prelabel `.txt` + ảnh preview → đo mAP/AP/latency/correction rate so với GT → xuất báo cáo JSON.

---

## 2. `main.py` — Entry point

**Vai trò**: Parse CLI, tạo `PipelineConfig`, gọi `PreLabelPipeline.prepare() → run()`, in summary. Bắt `KeyboardInterrupt` graceful.

| Arg                    | Kiểu  | Default         | Ý nghĩa                                                                                                             |
| ---------------------- | ----- | --------------- | ------------------------------------------------------------------------------------------------------------------- |
| `--model`              | str   | **required**    | Tên/path model. `rtdetr` trong tên → load `RTDETR`, ngược lại `YOLO`                                                |
| `--input`              | Path  | **required**    | Folder ảnh hoặc file `.zip` (tự giải nén)                                                                           |
| `--output`             | Path  | **required**    | Folder output gốc                                                                                                   |
| `--gt`                 | Path  | None            | Folder GT (yolo/voc/supervisely) **hoặc** file COCO `.json`. Không có → mAP=0                                       |
| `--ann-format`         | enum  | `yolo`          | `yolo` / `coco` / `voc` / `supervisely` / `datasetninja`                                                            |
| `--gt-geometry`        | list  | `["rectangle"]` | Supervisely: geometry nào tính là GT. `rectangle` (bbox thuần), `polygon`, `line`. Polygon/line → convert sang bbox |
| `--class-map`          | Path  | None            | JSON `{classTitle: model_class_id}`. Override auto-map từ `model.names`                                             |
| `--skip-missing-gt`    | flag  | **on**          | Ảnh không có GT → bỏ khỏi metric (vẫn prelabel)                                                                     |
| `--include-missing-gt` | flag  | —               | Ngược lại: mọi prediction trên ảnh không GT = False Positive                                                        |
| `--framework`          | enum  | `ultralytics`   | ultralytics, onnx, torchvision, custom |
| `--conf-threshold`     | float | 0.25            | Ngưỡng confidence giữ prediction                                                                                    |
| `--iou-threshold`      | float | 0.7             | Ngưỡng IoU cho NMS                                                                                                  |
| `--correction-iou`     | float | 0.5             | Ngưỡng IoU để prediction được coi là "khớp GT" (không cần sửa)                                                      |
| `--device`             | str   | `cuda`          | `cuda`, `cuda:0`, `cpu`, `mps`. Tự fallback CPU nếu CUDA không khả dụng                                             |

---

## 3. `pipeline.py` — Class `PreLabelPipeline`

**Vai trò**: Điều phối toàn bộ vòng đời pipeline.

**Methods chính**:

- `prepare()` — Check deps, tạo thư mục, resolve input, tìm ảnh, build GT loader, load model, sync class map
- `run()` — Loop qua ảnh (try/except per ảnh), tích lũy predictions/targets, tính metric, ghi báo cáo
- `_process_one(img_path)` — Đọc ảnh → infer → load GT → save prelabel `.txt` + preview ảnh
- `_infer(img)` — `model.predict()` với `save=False`, `project=tempdir` (tránh ghi vào `runs/`)
- `_save_preview(img, pred, img_path)` — Vẽ box + tên class + score, mỗi class 1 màu cố định
- `_safe_imread` / `_safe_imwrite` — Xử lý Unicode Windows (dùng `imencode`/`imdecode`)
- `_sync_class_map_with_model()` — Map `classTitle` GT → `model.names` ID (chỉ Supervisely)
- `_record_error(img_path, exc)` — Log + append traceback vào `errors[]`
- `_write_reports()` — Ghi 3 file JSON cuối

**Error handling**:

- Mỗi ảnh có try/except riêng → 1 ảnh lỗi không dừng batch
- `KeyboardInterrupt` → vẫn ghi báo cáo với dữ liệu đã xử lý
- `_safe_imwrite` raise lỗi rõ ràng file/thư mục gây `PermissionError`

---

## 4. `config.py` — `PipelineConfig` (dataclass)

Chứa toàn bộ tham số runtime. Method `model_name()` = `Path(model_path).stem`.

**Output template**:

```text
<output>/
├── <model_name>_prelabel/          # .txt YOLO (cx cy w h normalized)
├── <model_name>_preview_label/     # ảnh vẽ box + class_name + score
├── <model_name>_output/            # summary.json, report.json, error_report.json
└── <model_name>_pipeline.log
```

---

## 5. `metrics.py`

| Function                                              | Trả về | Ý nghĩa                                                                     |
| ----------------------------------------------------- | ------ | --------------------------------------------------------------------------- |
| `compute_map(preds, targets, class_names)`            | dict   | `{mAP, mAP_50, mAP_75, AP_per_class, iou_thresholds, num_evaluated_images}` |
| `compute_latency_ms(total_images, total_sec)`         | float  | `(total_sec / total_images) × 1000`                                         |
| `compute_correction_rate(preds, targets, iou_thresh)` | float  | `1 − (correct_preds / total_preds)`                                         |
| `_box_iou(b1, b2)`                                    | tensor | IoU matrix giữa 2 tập box                                                   |

**Định nghĩa metric**:

- **mAP** = mAP@0.5:0.95 — trung bình AP trên 10 ngưỡng IoU `[0.50, 0.55, ..., 0.95]` (COCO standard)
- **mAP_50** = mAP@0.50 — Pascal VOC style
- **mAP_75** = mAP@0.75 — strict
- **AP_per_class** — AP từng class @0.5:0.95 (cần `torchmetrics extended_summary=True`, defensive với shape lạ)
- **Correction rate** — tỷ lệ prediction **không khớp GT cùng class** với IoU ≥ ngưỡng. Proxy cho "bao nhiêu % prediction cần con người sửa"

**Hằng số**: `IOU_THRESHOLDS_COCO = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]`

---

## 6. `utils.py`

| Item                            | Vai trò                                                                                                             |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `Logger` class                  | Ghi console + file. Methods: `info/ok/warning/error/progress` với prefix `[INFO]/[OK]/[WARNING]/[ERROR]/[PROGRESS]` |
| `resolve_input(path, temp_dir)` | ZIP → giải nén vào temp; folder → trả nguyên                                                                        |
| `find_images(root)`             | Đệ quy tìm `.jpg/.jpeg/.png/.bmp/.tif/.tiff/.webp`                                                                  |
| `write_json(path, data)`        | Ghi JSON an toàn, tạo thư mục cha                                                                                   |

---

## 7. `gt_loader.py` — 4 loader

**Abstract** `BaseGtLoader`: methods `resolve(image_path, image_root) → Path|None` và `load(gt_path, image_path) → {boxes, labels}`.

| Class                 | Format                        | Input  | Ghi chú                                   |
| --------------------- | ----------------------------- | ------ | ----------------------------------------- |
| `YoloGtLoader`        | `.txt` (cx cy w h normalized) | Folder | Thử nested + flat                         |
| `CocoGtLoader`        | 1 file `.json`                | File   | Raise `IsADirectoryError` nếu trỏ folder  |
| `VocGtLoader`         | `.xml`                        | Folder | Parse `<object><bndbox>`                  |
| `SuperviselyGtLoader` | `<image>.jpg.json`            | Folder | **Loader chính** cho BDD100K/DatasetNinja |

**`SuperviselyGtLoader`**:

- Params: `geometry_filter=("rectangle",)`, `class_map`, `min_box_area=1.0`
- Object có `geometryType`: `rectangle` (bbox), `polygon` (vùng), `line` (đường)
- Chỉ lấy geometry trong filter, polygon/line → convert sang bbox min/max
- Track `stats: {kept, filtered_geometry, degenerate, unknown_class}`
- Methods: `scan_class_titles()`, `set_class_map()`, `resolve()`, `load()`

**Factory**: `build_gt_loader(gt_path, ann_format, class_map, geometry_filter)`

---

## 8. `preview_gt.py` — Preview ảnh

**Vai trò**: Vẽ bbox từ GT Supervisely ra ảnh. **Có 2 mode**:

### Mode 1: GT only (mặc định)

```powershell
python preview_gt.py --gt ./gt --images ./images --output ./preview_gt
```

### Mode 2: Side-by-side GT ↔ Prelabel

```powershell
python preview_gt.py --gt ./gt --images ./images --output ./preview_cmp `
  --preview-with-prelabel --prelabel ./prelabel/yolo26m_prelabel `
  --class-names ./class_names.json
```

Output mỗi ảnh: `<stem>_compare.jpg` — **trái = GT | phải = Prelabel**, có separator trắng 4px, mỗi bên có header riêng `"GT [N boxes] car: 5..."` / `"Prelabel [M boxes]..."`.

| Arg                       | Default  | Ý nghĩa                                                      |
| ------------------------- | -------- | ------------------------------------------------------------ |
| `--gt`                    | required | Folder GT Supervisely `.json`                                |
| `--images`                | required | Folder ảnh gốc                                               |
| `--output`                | required | Folder xuất preview                                          |
| `--no-header`             | off      | Tắt header tổng quan                                         |
| `--preview-with-prelabel` | off      | Bật side-by-side                                             |
| `--prelabel`              | None     | Folder `.txt` prelabel (thường `<output>/<model>_prelabel/`) |
| `--class-names`           | None     | JSON `{id: name}` để hiện tên class prelabel                 |

**Hành vi cố định**: chỉ vẽ `geometryType == "rectangle"`, bỏ polygon/line. Màu class ổn định (cùng class = cùng màu). Lỗi per-file không dừng batch. Xuất `_errors.json` nếu có lỗi.

---

## 9. `convert.py` — Convert annotation formats

**Format chuẩn = COCO JSON**. Lý do: de-facto cho object detection, `torchmetrics`/`pycocotools` đọc trực tiếp, 1 file duy nhất, hỗ trợ polygon, tương thích Roboflow/CVAT/Detectron2/MMDetection.

**Hỗ trợ N×N**: `supervisely ↔ coco ↔ yolo ↔ voc` (mọi chiều).

```powershell
python convert.py --source ./gt --source-format supervisely --images ./images `
  --gt-geometry rectangle `
  --categories person car truck bus ... `
  --output ./converted --output-format coco --split train
```

| Arg               | Ý nghĩa                                                  |
| ----------------- | -------------------------------------------------------- |
| `--source`        | Folder GT (hoặc file .json cho COCO)                     |
| `--source-format` | `supervisely` / `datasetninja` / `coco` / `yolo` / `voc` |
| `--images`        | Folder ảnh (bắt buộc cho supervisely/yolo/voc)           |
| `--output`        | Folder output                                            |
| `--output-format` | `coco` / `yolo` / `voc` / `supervisely`                  |
| `--categories`    | List tên class (override auto-detect)                    |
| `--gt-geometry`   | `rectangle`/`polygon`/`line` (cho Supervisely)           |
| `--classes-file`  | `classes.txt` cho YOLO loader                            |
| `--split`         | Tên split → `instances_<split>.json`                     |

**Hành vi**: giữ nguyên tên file gốc + subdir. Ảnh `foo.jpg` → prelabel `foo.txt`, GT VOC `foo.xml`, GT Supervisely `foo.jpg.json`. Có hàm `verify_alignment()` + `verify_gt_filenames()` kiểm chứng sau convert.

---

## 10. `install_torch.py` — Auto install PyTorch

**Mặc định cài GPU (CUDA)**. Chỉ cài CPU khi có flag `--cpu`.

**Logic**:

1. Không có `--cpu` → detect `nvidia-smi`, đọc driver major, chọn cu124 (driver≥550) / cu121 (≥530) / cu118 (≥520). Không detect được → vẫn thử cu124
2. `pip uninstall -y torch torchvision torchaudio` trước (tránh pip coi `2.15.0+cpu` và `2.15.0+cu124` là cùng version)
3. `pip install --force-reinstall --no-cache-dir --timeout 600 --retries 5`
4. Fallback mirror `sonatype-nexus-community/pytorch-pypi` nếu server chính thức reset
5. Verify: bắt buộc `+cu` trong `torch.__version__` + `torch.cuda.is_available() == True`

| Arg                     | Ý nghĩa               |
| ----------------------- | --------------------- |
| `--cpu`                 | Ép cài CPU            |
| `--force-cu124/121/118` | Ép CUDA build cụ thể  |
| `--dry-run`             | Chỉ in kế hoạch       |
| `--no-mirror`           | Không fallback mirror |
| `--uninstall-only`      | Gỡ bản cũ rồi thoát   |

---

## 11. Output artifacts

### `summary.json`

```json
{
  "model": "yolo26m.pt", "framework": "ultralytics",
  "total_images": 1000, "processed_images": 998, "failed_images": 2,
  "evaluated_images": 950, "missing_gt_images": 48,
  "mAP": 0.3421, "mAP_50": 0.5218, "mAP_75": 0.3612,
  "mAP_primary_metric": "mAP@0.5:0.95",
  "mAP_iou_thresholds": [0.5, 0.55, ..., 0.95],
  "AP_per_class": {"person": 0.451, "car": 0.622, "truck": 0.385},
  "latency_ms": 18.4, "correction_rate": 0.41, "total_time_sec": 183.7,
  "gt_geometry": ["rectangle"],
  "gt_stats": {"kept": 7654, "filtered_geometry": 12000, "degenerate": 0, "unknown_class": 0}
}
```

### `report.json`

`{summary, per_image: {num_predictions: [...], num_ground_truths: [...]}}`

### `error_report.json`

`{errors: [{file, error, traceback}]}`

---

## 12. Logging convention

`[INFO]` chung · `[OK]` xong bước · `[WARNING]` cảnh báo · `[ERROR]` lỗi 1 file (tiếp tục) · `[PROGRESS]` tiến độ ~5%. Ghi console + `<output>/<model>_pipeline.log`.

---

## 13. Error handling

| Tình huống               | Hành vi                                                              |
| ------------------------ | -------------------------------------------------------------------- |
| Thiếu package            | `ImportError` rõ tên + lệnh cài, dừng `prepare()`                    |
| 1 ảnh lỗi (đọc/infer/GT) | `[ERROR]` + traceback vào `error_report.json`, **tiếp tục ảnh khác** |
| 1 file GT hỏng           | Như trên                                                             |
| Ảnh không có GT          | `[WARNING]` lần đầu, tăng `missing_gt_count`, bỏ khỏi metric         |
| `Ctrl+C`                 | Bắt `KeyboardInterrupt`, ghi báo cáo dữ liệu đã xử lý                |
| Output đã tồn tại        | `[WARNING]`, vẫn ghi                                                 |
| Path Unicode Windows     | `imencode`/`imdecode` thay `imread`/`imwrite`                        |
| CUDA không khả dụng      | `[WARNING]`, fallback CPU                                            |

---

## 14. Model support

| Model              | Load qua             | Output                |
| ------------------ | -------------------- | --------------------- |
| YOLO (mọi version) | `ultralytics.YOLO`   | `boxes.xyxy/conf/cls` |
| RT-DETR            | `ultralytics.RTDETR` | Như YOLO              |

Tự nhận diện qua `"rtdetr"` trong tên file. RT-DETR chậm hơn YOLO 2–4× nhưng không khác pipeline.

---

## 15. Ví dụ command

```powershell
# Prelabel + đánh giá với GT Supervisely (YOLO)
python script/main.py --model yolo26m.pt --input ./images --gt ./gt `
  --ann-format supervisely --gt-geometry rectangle `
  --output ./prelabel --device cuda

# RT-DETR cùng GT
python script/main.py --model rtdetr-l.pt --input ./images --gt ./gt `
  --ann-format supervisely --gt-geometry rectangle `
  --output ./prelabel_rtdetr --device cuda

# Preview side-by-side GT vs Prelabel
python script/preview_gt.py --gt ./gt --images ./images `
  --preview-with-prelabel --prelabel ./prelabel/yolo26m_prelabel `
  --class-names ./class_names.json --output ./preview_compare

# Convert Supervisely → COCO
python script/convert.py --source ./gt --source-format supervisely `
  --images ./images --output ./coco --output-format coco --split train

# Cài PyTorch (mặc định GPU)
python script/install_torch.py
```

---

## 16. Gợi ý cho thiết kế UI

**Màn hình chính**: form config (model picker, images folder, gt folder, dropdown format/geometry/device, sliders threshold) + nút Run.

**Màn hình progress**: progress bar, live log (filter INFO/WARNING/ERROR), counters (processed/failed/missing_gt), nút Cancel.

**Màn hình kết quả**: 4 metric card (mAP/mAP_50/mAP_75/correction_rate), bảng per-image, `gt_stats`, `AP_per_class` bar chart, link tải 3 JSON + log.

**Màn hình preview**: grid ảnh `_preview_label/`, chế độ side-by-side (trái GT / phải Prelabel), filter ảnh lỗi.
