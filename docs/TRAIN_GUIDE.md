# Hướng dẫn Script Train Models (`script/train.py`)

> [Runner 2D](RUNNERS.md) · Train vẫn dùng Ultralytics. Để đánh giá best.pt chọn ultralytics. Với RT-DETR đặt tên chứa rtdetr. ONNX chỉ dùng sau export và đối chứng.


## 1. Mục đích
[train.py](../script/train.py) dùng để **fine-tune (huấn luyện lại)** các model Object Detection của Ultralytics (**RT-DETR** và **YOLO**) trên bộ dữ liệu riêng của dự án (như BDD100K hoặc nhãn đã chỉnh sửa từ Workspace). Sau khi train xong, file trọng số `best.pt` có thể đưa trực tiếp vào hệ thống Benchmark/Prelabel để đánh giá và so sánh với model gốc.

## 2. Các thành phần chính trong `script/train.py`
- `TrainConfig`: Dataclass lưu toàn bộ cấu hình huấn luyện (model, dữ liệu, hyperparameters, phần cứng, augmentation, output).
- `resolve_device(requested)`: Kiểm tra GPU CUDA; tự động fallback sang `cpu` nếu máy không có CUDA.
- `load_model(model_path)`: Tự động chọn `ultralytics.RTDETR` nếu tên model chứa `rtdetr`, ngược lại dùng `ultralytics.YOLO`.
- `prepare_yolo_dataset(cfg)`:
  - Nếu có `--data`: dùng thẳng file `data.yaml`.
  - Nếu truyền `--images` + `--gt`: gọi `convert_to_yolo()` từ [convert.py](../script/convert.py) để chuyển đổi nhãn (`supervisely`, `datasetninja`, `coco`, `voc`, `yolo`) sang YOLO `.txt`, chia tập `train`/`val` theo `--val-split`, và tự sinh file `data.yaml`.
- `build_train_kwargs(cfg, data_yaml, device)`: Gom tham số để truyền vào `model.train(...)`.
- `run_training(cfg)`: Điều phối toàn bộ quá trình train và in ra đường dẫn `best.pt` / `last.pt`.

## 3. Bảng giải thích các thông số CLI

### Nhóm 1: Model & Dữ liệu
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--model` | *(bắt buộc)* | Tên hoặc đường dẫn file `.pt` (vd: `rtdetr-l.pt`, `yolo11m.pt`) |
| `--data` | `None` | Đường dẫn `data.yaml` chuẩn YOLO (nếu đã chuẩn bị sẵn) |
| `--images` | `None` | Thư mục ảnh gốc (khi chưa có `data.yaml`) |
| `--gt` | `None` | Thư mục hoặc file GT gốc (khi chưa có `data.yaml`) |
| `--ann-format` | `datasetninja` | Định dạng GT gốc: `supervisely`, `datasetninja`, `coco`, `voc`, `yolo` |
| `--gt-geometry` | `["rectangle"]` | Loại hình học giữ lại cho Supervisely (`rectangle`, `polygon`, `line`) |
| `--categories` | `None` | Danh sách tên class cần giữ lại (mặc định lấy tất cả) |
| `--classes-file` | `None` | File `classes.txt` khi `--ann-format yolo` |
| `--val-split` | `0.2` | Tỷ lệ ảnh tách sang tập validation (`0 < val-split < 1`) |
| `--dataset-out` | `runs/prepared_dataset` | Thư mục lưu dataset sau khi convert & chia `train`/`val` |

### Nhóm 2: Hyperparameters huấn luyện
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--epochs` | `50` | Số epoch huấn luyện tối đa |
| `--batch` | `8` | Batch size (`-1` để Ultralytics tự tính theo VRAM) |
| `--imgsz` | `640` | Kích thước ảnh đầu vào (pixel) |
| `--lr0` | `0.01` | Learning rate khởi tạo |
| `--lrf` | `0.01` | Hệ số learning rate cuối (`final_lr = lr0 * lrf`) |
| `--optimizer` | `auto` | Bộ tối ưu: `auto`, `SGD`, `Adam`, `AdamW`, `NAdam`, `RAdam`, `RMSProp` |
| `--weight-decay` | `0.0005` | Hệ số L2 regularization chống overfitting |
| `--patience` | `20` | Số epoch chờ nếu không cải thiện trước khi Early Stopping |
| `--seed` | `42` | Seed ngẫu nhiên để tái lập kết quả |

### Nhóm 3: Phần cứng & Hiệu năng
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--device` | `cuda` | Thiết bị chạy (`cuda`, `cuda:0`, `cpu`, `mps`) |
| `--workers` | `4` | Số luồng DataLoader đọc ảnh song song |
| `--no-amp` | `False` | Tắt Mixed Precision FP16 (mặc định bật AMP) |
| `--cache` | `false` | Cache ảnh (`false`, `true`, `ram`, `disk`) |

### Nhóm 4: Data Augmentation
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--mosaic` | `1.0` | Xác suất ghép 4 ảnh (`0.0` để tắt) |
| `--mixup` | `0.0` | Xác suất trộn 2 ảnh |
| `--fliplr` | `0.5` | Xác suất lật ngang ảnh |
| `--degrees` | `0.0` | Góc xoay ngẫu nhiên tối đa (`+/-` độ) |
| `--hsv-h` / `--hsv-s` / `--hsv-v` | `0.015` / `0.7` / `0.4` | Nhiễu màu Hue / Saturation / Value |

### Nhóm 5: Output & Checkpoint
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--project` | `runs/train` | Thư mục gốc lưu kết quả các lần train |
| `--name` | `exp` | Tên thư mục con của lần train hiện tại |
| `--exist-ok` | `False` | Ghi đè nếu `project/name` đã tồn tại |
| `--save-period` | `-1` | Lưu thêm checkpoint mỗi N epoch (`-1` = chỉ lưu `best.pt` và `last.pt`) |
| `--resume` | `False` | Train tiếp từ checkpoint `last.pt` truyền ở `--model` |

## 4. Ví dụ lệnh chạy

```powershell
# 1. Train RT-DETR từ ảnh + GT DatasetNinja
.\.venv\Scripts\python.exe script/train.py --model rtdetr-l.pt --images path/to/img --gt path/to/ann --ann-format datasetninja --val-split 0.2 --epochs 50 --batch 8 --device cuda

# 2. Train từ data.yaml có sẵn
.\.venv\Scripts\python.exe script/train.py --model rtdetr-l.pt --data dataset/data.yaml --epochs 50 --batch 8

# 3. Train tiếp từ checkpoint bị gián đoạn
.\.venv\Scripts\python.exe script/train.py --model runs/train/exp/weights/last.pt --resume
```
