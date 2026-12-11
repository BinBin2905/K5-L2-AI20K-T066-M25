"""train.py — Script huấn luyện (fine-tune) model Object Detection (RT-DETR & YOLO).

Chức năng chính:
    1. Hỗ trợ cả 2 dòng model của Ultralytics:
       - RT-DETR (ví dụ: rtdetr-l.pt, rtdetr-x.pt)
       - YOLO (ví dụ: yolo11m.pt, yolo26m.pt, ...)
    2. Hỗ trợ 2 cách truyền dữ liệu:
       - Cách 1: Truyền trực tiếp file cấu hình chuẩn YOLO (`--data path/to/data.yaml`).
       - Cách 2: Truyền thư mục ảnh (`--images`) + thư mục/file GT (`--gt`) theo các
         định dạng supervisely / datasetninja / coco / voc / yolo. Script sẽ tự
         convert nhãn về YOLO `.txt` (qua `script/convert.py`), chia tập train/val
         và sinh file `data.yaml`.
    3. Hỗ trợ train tiếp từ checkpoint (`--resume`), tự fallback CPU nếu thiếu CUDA,
       và xuất đường dẫn trọng số `best.pt` để đưa vào hệ thống Benchmark/Prelabel.

Ví dụ chạy nhanh:
    # Cách 1: Dùng sẵn data.yaml
    python script/train.py --model rtdetr-l.pt --data dataset/data.yaml --epochs 50 --batch 8

    # Cách 2: Tự convert từ DatasetNinja/Supervisely + chia train/val
    python script/train.py --model rtdetr-l.pt --images ./img --gt ./ann \\
        --ann-format datasetninja --val-split 0.2 --epochs 50 --device cuda
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import torch

# Đảm bảo import được các module anh em trong thư mục script/ dù chạy từ root hay từ script/
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from convert import convert_to_yolo  # noqa: E402
from utils import find_images  # noqa: E402


# ==============================================================================
# 1. CẤU HÌNH HUẤN LUYỆN (TrainConfig)
# ==============================================================================
@dataclass
class TrainConfig:
    """Chứa toàn bộ tham số điều khiển quá trình huấn luyện model."""

    # --- Nhóm 1: Model & Dữ liệu ---
    model: str  # Tên hoặc đường dẫn file trọng số (.pt), ví dụ: rtdetr-l.pt, yolo11m.pt
    data: Optional[Path] = None  # Đường dẫn file data.yaml chuẩn YOLO (ưu tiên nếu có)
    images: Optional[Path] = None  # Thư mục ảnh gốc (dùng khi chưa có data.yaml)
    gt: Optional[Path] = None  # Thư mục hoặc file GT gốc (dùng khi chưa có data.yaml)
    ann_format: str = "datasetninja"  # Định dạng GT gốc: supervisely/datasetninja/coco/voc/yolo
    gt_geometry: list[str] = field(default_factory=lambda: ["rectangle"])  # Loại hình học GT (Supervisely)
    categories: Optional[list[str]] = None  # Danh sách class cần giữ (None = lấy tất cả)
    classes_file: Optional[Path] = None  # File classes.txt (nếu ann_format == "yolo")
    val_split: float = 0.2  # Tỷ lệ ảnh tách sang tập validation (0.0 < val_split < 1.0)
    dataset_out: Path = Path("runs/prepared_dataset")  # Nơi lưu dataset đã convert & chia train/val

    # --- Nhóm 2: Hyperparameters huấn luyện ---
    epochs: int = 50  # Tổng số epoch huấn luyện
    batch: int = 8  # Số ảnh mỗi batch (-1 để Ultralytics tự tính AutoBatch)
    imgsz: int = 640  # Kích thước cạnh ảnh đầu vào (pixel, bội số của 32)
    lr0: float = 0.01  # Learning rate khởi tạo (initial learning rate)
    lrf: float = 0.01  # Tỷ lệ learning rate cuối cùng so với lr0 (final_lr = lr0 * lrf)
    optimizer: str = "auto"  # Bộ tối ưu: auto / SGD / Adam / AdamW / NAdam / RAdam / RMSProp
    weight_decay: float = 0.0005  # Hệ số phạt L2 regularization chống overfitting
    patience: int = 20  # Số epoch chờ nếu val metric không cải thiện trước khi dừng sớm (Early Stopping)
    seed: int = 42  # Seed ngẫu nhiên để tái lập kết quả chia dữ liệu và khởi tạo trọng số

    # --- Nhóm 3: Phần cứng & Hiệu năng ---
    device: str = "cuda"  # Thiết bị chạy: cuda, cuda:0, cpu, mps (tự fallback cpu nếu thiếu GPU)
    workers: int = 4  # Số luồng DataLoader đọc ảnh song song (trên Windows đặt 0-4 nếu gặp lỗi RAM)
    amp: bool = True  # Bật Automatic Mixed Precision (FP16) giúp train nhanh và tiết kiệm VRAM
    cache: str = "false"  # Cache ảnh vào RAM/disk để đọc nhanh hơn: false / ram / disk

    # --- Nhóm 4: Tăng cường dữ liệu (Data Augmentation) ---
    mosaic: float = 1.0  # Xác suất ghép 4 ảnh (0.0 - 1.0). Đặt 0.0 để tắt
    mixup: float = 0.0  # Xác suất trộn 2 ảnh (0.0 - 1.0)
    fliplr: float = 0.5  # Xác suất lật ngang ảnh (0.0 - 1.0)
    degrees: float = 0.0  # Góc xoay ngẫu nhiên tối đa (+/- độ)
    hsv_h: float = 0.015  # Biên độ nhiễu Hue (màu sắc)
    hsv_s: float = 0.7  # Biên độ nhiễu Saturation (độ bão hòa)
    hsv_v: float = 0.4  # Biên độ nhiễu Value (độ sáng)

    # --- Nhóm 5: Output & Checkpoint ---
    project: Path = Path("runs/train")  # Thư mục gốc chứa các lần chạy train
    name: str = "exp"  # Tên thư mục con của lần chạy này (vd: runs/train/exp)
    exist_ok: bool = False  # Cho phép ghi đè thư mục project/name nếu đã tồn tại
    save_period: int = -1  # Lưu thêm checkpoint mỗi N epoch (-1 = chỉ lưu best.pt và last.pt)
    resume: bool = False  # True nếu muốn train tiếp từ checkpoint last.pt truyền ở --model


# ==============================================================================
# 2. CÁC HÀM TIỆN ÍCH (Device, Model Loader, Chuẩn bị Dataset)
# ==============================================================================
def resolve_device(requested: str) -> str:
    """Kiểm tra thiết bị yêu cầu; tự động fallback sang CPU nếu CUDA không khả dụng."""
    req = requested.strip().lower()
    if req.startswith("cuda") and not torch.cuda.is_available():
        print("[WARNING] CUDA không khả dụng trên máy này — tự động chuyển sang CPU.")
        return "cpu"
    return requested


def load_model(model_path: str):
    """Khởi tạo đối tượng model Ultralytics tương ứng (RTDETR hoặc YOLO)."""
    stem_lower = Path(model_path).stem.lower()
    if "rtdetr" in stem_lower:
        from ultralytics import RTDETR

        print(f"[INFO] Nạp model RT-DETR: {model_path}")
        return RTDETR(model_path)

    from ultralytics import YOLO

    print(f"[INFO] Nạp model YOLO: {model_path}")
    return YOLO(model_path)


def _write_data_yaml(yaml_path: Path, dataset_root: Path, class_names: list[str]) -> None:
    """Ghi file data.yaml theo chuẩn Ultralytics (hỗ trợ cả tên class có dấu cách)."""
    lines = [
        f"path: {dataset_root.resolve().as_posix()}",
        "train: train/images",
        "val: val/images",
        "",
        f"nc: {len(class_names)}",
        "names:",
    ]
    for idx, cls_name in enumerate(class_names):
        lines.append(f"  {idx}: {json.dumps(cls_name, ensure_ascii=False)}")
    yaml_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def prepare_yolo_dataset(cfg: TrainConfig) -> Path:
    """Trả về đường dẫn file data.yaml hợp lệ (dùng sẵn hoặc tự convert + chia train/val)."""
    if cfg.data is not None:
        if not cfg.data.exists():
            raise FileNotFoundError(f"Không tìm thấy file data.yaml: {cfg.data}")
        return cfg.data.resolve()

    if cfg.images is None or cfg.gt is None:
        raise ValueError("Cần truyền `--data <data.yaml>` HOẶC truyền đủ `--images` và `--gt`.")
    if not (0.0 < cfg.val_split < 1.0):
        raise ValueError(f"--val-split phải nằm trong khoảng (0, 1), nhận được: {cfg.val_split}")

    images_dir = cfg.images.resolve()
    gt_path = cfg.gt.resolve()
    if not images_dir.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục ảnh: {images_dir}")
    if not gt_path.exists():
        raise FileNotFoundError(f"Không tìm thấy đường dẫn GT: {gt_path}")

    out_root = cfg.dataset_out.resolve()
    raw_labels_dir = out_root / "_raw_yolo_labels"
    if out_root.exists():
        shutil.rmtree(out_root)
    raw_labels_dir.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Đang convert GT ({cfg.ann_format}) -> YOLO .txt ...")
    stats = convert_to_yolo(
        gt_path=gt_path,
        ann_format=cfg.ann_format,
        images_dir=images_dir,
        output_dir=raw_labels_dir,
        categories=cfg.categories,
        geometry_filter=tuple(cfg.gt_geometry),
        classes_file=cfg.classes_file,
    )
    print(f"[OK] Thống kê convert GT: {stats}")

    classes_txt = raw_labels_dir / "classes.txt"
    if not classes_txt.exists():
        raise RuntimeError("Convert GT thất bại: không tạo được classes.txt")
    class_names = [c.strip() for c in classes_txt.read_text(encoding="utf-8").splitlines() if c.strip()]
    if not class_names:
        raise RuntimeError("Không tìm thấy class nào trong GT sau khi convert.")

    all_images = find_images(images_dir)
    if len(all_images) < 2:
        raise ValueError(f"Cần ít nhất 2 ảnh để chia train/val, tìm thấy: {len(all_images)}")

    # Chia train / val ngẫu nhiên có kiểm soát bằng seed
    rng = random.Random(cfg.seed)
    shuffled = list(all_images)
    rng.shuffle(shuffled)
    val_count = max(1, int(round(len(shuffled) * cfg.val_split)))
    val_images = shuffled[:val_count]
    train_images = shuffled[val_count:]
    if not train_images:
        train_images, val_images = shuffled[:-1], shuffled[-1:]

    for split_name, split_imgs in (("train", train_images), ("val", val_images)):
        img_out = out_root / split_name / "images"
        lbl_out = out_root / split_name / "labels"
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)

        for img_path in split_imgs:
            rel = img_path.relative_to(images_dir)
            dst_img = img_out / rel
            dst_img.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img_path, dst_img)

            # Tìm file nhãn tương ứng đã convert (giữ cấu trúc tương đối hoặc theo stem)
            src_lbl = (raw_labels_dir / rel).with_suffix(".txt")
            if not src_lbl.exists():
                src_lbl = raw_labels_dir / f"{img_path.stem}.txt"
            dst_lbl = (lbl_out / rel).with_suffix(".txt")
            dst_lbl.parent.mkdir(parents=True, exist_ok=True)
            if src_lbl.exists():
                shutil.copy2(src_lbl, dst_lbl)
            else:
                # Ảnh không có object vẫn cần file .txt rỗng (background image)
                dst_lbl.write_text("", encoding="utf-8")

    shutil.rmtree(raw_labels_dir, ignore_errors=True)
    yaml_path = out_root / "data.yaml"
    _write_data_yaml(yaml_path, out_root, class_names)
    print(
        f"[OK] Đã chuẩn bị dataset tại {out_root}: "
        f"train={len(train_images)} ảnh, val={len(val_images)} ảnh, {len(class_names)} classes."
    )
    return yaml_path


def build_train_kwargs(cfg: TrainConfig, data_yaml: Optional[Path], device: str) -> dict[str, Any]:
    """Tổng hợp dictionary tham số truyền vào `model.train(...)` của Ultralytics."""
    cache_val: bool | str
    if cfg.cache.lower() == "false":
        cache_val = False
    elif cfg.cache.lower() == "true":
        cache_val = True
    else:
        cache_val = cfg.cache.lower()

    kwargs: dict[str, Any] = {
        "epochs": cfg.epochs,
        "batch": cfg.batch,
        "imgsz": cfg.imgsz,
        "lr0": cfg.lr0,
        "lrf": cfg.lrf,
        "optimizer": cfg.optimizer,
        "weight_decay": cfg.weight_decay,
        "patience": cfg.patience,
        "seed": cfg.seed,
        "device": device,
        "workers": cfg.workers,
        "amp": cfg.amp,
        "cache": cache_val,
        "mosaic": cfg.mosaic,
        "mixup": cfg.mixup,
        "fliplr": cfg.fliplr,
        "degrees": cfg.degrees,
        "hsv_h": cfg.hsv_h,
        "hsv_s": cfg.hsv_s,
        "hsv_v": cfg.hsv_v,
        "project": str(cfg.project.resolve()),
        "name": cfg.name,
        "exist_ok": cfg.exist_ok,
        "save_period": cfg.save_period,
        "resume": cfg.resume,
    }
    if data_yaml is not None:
        kwargs["data"] = str(data_yaml)
    return kwargs


# ==============================================================================
# 3. HÀM CHẠY HUẤN LUYỆN CHÍNH
# ==============================================================================
def run_training(cfg: TrainConfig) -> dict[str, Any]:
    """Thực thi huấn luyện và trả về thông tin checkpoint + kết quả."""
    device = resolve_device(cfg.device)
    data_yaml: Optional[Path] = None if cfg.resume else prepare_yolo_dataset(cfg)

    model = load_model(cfg.model)
    train_kwargs = build_train_kwargs(cfg, data_yaml, device)

    print("[INFO] Bắt đầu huấn luyện với cấu hình:")
    print(json.dumps(train_kwargs, ensure_ascii=False, indent=2))

    results = model.train(**train_kwargs)
    save_dir = Path(getattr(results, "save_dir", cfg.project / cfg.name))
    best_pt = save_dir / "weights" / "best.pt"
    last_pt = save_dir / "weights" / "last.pt"

    summary = {
        "model": cfg.model,
        "device": device,
        "save_dir": str(save_dir),
        "best_weights": str(best_pt) if best_pt.exists() else None,
        "last_weights": str(last_pt) if last_pt.exists() else None,
    }
    print("\n[OK] Hoàn tất huấn luyện!")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if best_pt.exists():
        print(f"[TIP] Bạn có thể copy '{best_pt}' vào thư mục models để chạy Benchmark/Prelabel.")
    return summary


# ==============================================================================
# 4. ĐỊNH NGHĨA CLI ARGUMENTS (Có chú thích đầy đủ từng thông số)
# ==============================================================================
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Train / Fine-tune model RT-DETR & YOLO (Ultralytics)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    g_data = p.add_argument_group("1. Model & Dữ liệu")
    g_data.add_argument("--model", required=True, help="Tên hoặc đường dẫn file trọng số (.pt), vd: rtdetr-l.pt, yolo11m.pt")
    g_data.add_argument("--data", type=Path, default=None, help="Đường dẫn file data.yaml chuẩn YOLO (nếu đã chuẩn bị sẵn)")
    g_data.add_argument("--images", type=Path, default=None, help="Thư mục ảnh gốc (dùng khi chưa có data.yaml)")
    g_data.add_argument("--gt", type=Path, default=None, help="Thư mục/file nhãn GT gốc (dùng khi chưa có data.yaml)")
    g_data.add_argument("--ann-format", default="datasetninja", choices=["supervisely", "datasetninja", "coco", "voc", "yolo"], help="Định dạng GT đầu vào để convert sang YOLO")
    g_data.add_argument("--gt-geometry", nargs="+", default=["rectangle"], choices=["rectangle", "polygon", "line"], help="Loại hình học giữ lại khi đọc GT Supervisely")
    g_data.add_argument("--categories", nargs="+", default=None, help="Chỉ giữ lại các class được liệt kê (mặc định giữ tất cả)")
    g_data.add_argument("--classes-file", type=Path, default=None, help="File classes.txt nếu GT đầu vào ở định dạng yolo")
    g_data.add_argument("--val-split", type=float, default=0.2, help="Tỷ lệ ảnh tách sang tập validation (0 < val-split < 1)")
    g_data.add_argument("--dataset-out", type=Path, default=Path("runs/prepared_dataset"), help="Thư mục xuất dataset đã convert và chia train/val")

    g_hp = p.add_argument_group("2. Hyperparameters huấn luyện")
    g_hp.add_argument("--epochs", type=int, default=50, help="Số epoch huấn luyện tối đa")
    g_hp.add_argument("--batch", type=int, default=8, help="Batch size (-1 để tự động chọn theo VRAM)")
    g_hp.add_argument("--imgsz", type=int, default=640, help="Kích thước ảnh đầu vào (pixel)")
    g_hp.add_argument("--lr0", type=float, default=0.01, help="Learning rate khởi tạo")
    g_hp.add_argument("--lrf", type=float, default=0.01, help="Hệ số learning rate cuối (final_lr = lr0 * lrf)")
    g_hp.add_argument("--optimizer", default="auto", choices=["auto", "SGD", "Adam", "AdamW", "NAdam", "RAdam", "RMSProp"], help="Thuật toán tối ưu trọng số")
    g_hp.add_argument("--weight-decay", type=float, default=0.0005, help="Hệ số L2 regularization chống overfit")
    g_hp.add_argument("--patience", type=int, default=20, help="Số epoch chờ trước khi Early Stopping (0 để tắt)")
    g_hp.add_argument("--seed", type=int, default=42, help="Seed ngẫu nhiên để tái lập kết quả")

    g_hw = p.add_argument_group("3. Phần cứng & Hiệu năng")
    g_hw.add_argument("--device", default="cuda", help="Thiết bị train: cuda, cuda:0, cpu, mps (tự fallback cpu nếu thiếu GPU)")
    g_hw.add_argument("--workers", type=int, default=4, help="Số worker thread nạp dữ liệu song song")
    g_hw.add_argument("--no-amp", action="store_true", help="Tắt Mixed Precision FP16 (mặc định bật AMP)")
    g_hw.add_argument("--cache", default="false", choices=["false", "true", "ram", "disk"], help="Cache ảnh vào RAM/Disk để tăng tốc đọc dữ liệu")

    g_aug = p.add_argument_group("4. Data Augmentation")
    g_aug.add_argument("--mosaic", type=float, default=1.0, help="Xác suất ghép 4 ảnh Mosaic (0.0 để tắt)")
    g_aug.add_argument("--mixup", type=float, default=0.0, help="Xác suất trộn 2 ảnh MixUp")
    g_aug.add_argument("--fliplr", type=float, default=0.5, help="Xác suất lật ngang ảnh")
    g_aug.add_argument("--degrees", type=float, default=0.0, help="Góc xoay ảnh ngẫu nhiên (+/- độ)")
    g_aug.add_argument("--hsv-h", type=float, default=0.015, help="Nhiễu kênh màu Hue")
    g_aug.add_argument("--hsv-s", type=float, default=0.7, help="Nhiễu độ bão hòa Saturation")
    g_aug.add_argument("--hsv-v", type=float, default=0.4, help="Nhiễu độ sáng Value")

    g_out = p.add_argument_group("5. Output & Checkpoint")
    g_out.add_argument("--project", type=Path, default=Path("runs/train"), help="Thư mục gốc lưu kết quả train")
    g_out.add_argument("--name", default="exp", help="Tên thư mục con của lần train")
    g_out.add_argument("--exist-ok", action="store_true", help="Cho phép ghi đè nếu thư mục project/name đã tồn tại")
    g_out.add_argument("--save-period", type=int, default=-1, help="Lưu thêm checkpoint mỗi N epoch (-1 = chỉ lưu best/last)")
    g_out.add_argument("--resume", action="store_true", help="Train tiếp từ checkpoint last.pt truyền ở --model")

    return p


def main() -> int:
    args = build_parser().parse_args()
    cfg = TrainConfig(
        model=args.model,
        data=args.data,
        images=args.images,
        gt=args.gt,
        ann_format=args.ann_format,
        gt_geometry=args.gt_geometry,
        categories=args.categories,
        classes_file=args.classes_file,
        val_split=args.val_split,
        dataset_out=args.dataset_out,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        lr0=args.lr0,
        lrf=args.lrf,
        optimizer=args.optimizer,
        weight_decay=args.weight_decay,
        patience=args.patience,
        seed=args.seed,
        device=args.device,
        workers=args.workers,
        amp=not args.no_amp,
        cache=args.cache,
        mosaic=args.mosaic,
        mixup=args.mixup,
        fliplr=args.fliplr,
        degrees=args.degrees,
        hsv_h=args.hsv_h,
        hsv_s=args.hsv_s,
        hsv_v=args.hsv_v,
        project=args.project,
        name=args.name,
        exist_ok=args.exist_ok,
        save_period=args.save_period,
        resume=args.resume,
    )
    try:
        run_training(cfg)
        return 0
    except KeyboardInterrupt:
        print("\n[WARNING] Đã dừng huấn luyện bởi người dùng (Ctrl+C).")
        return 130
    except Exception as exc:
        print(f"[ERROR] Lỗi khi huấn luyện: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
