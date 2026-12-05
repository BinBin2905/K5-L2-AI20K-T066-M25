"""Pipeline chính: pre-label, preview, đánh giá, báo cáo."""

from __future__ import annotations

import json
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
import torch

from config import PipelineConfig
from metrics import (
    compute_correction_rate,
    compute_latency_ms,
    compute_map,
)
from gt_loader import BaseGtLoader, build_gt_loader
from utils import Logger, find_images, resolve_input, write_json


# Palette BGR — đủ cho ~20 class, xoay vòng nếu nhiều hơn
_CLASS_PALETTE = [
    (0, 255, 0),      # xanh lá
    (0, 128, 255),    # cam
    (255, 0, 0),      # xanh dương
    (0, 0, 255),      # đỏ
    (255, 0, 255),    # hồng
    (0, 255, 255),    # vàng
    (128, 0, 255),    # tím
    (255, 128, 0),    # xanh nhạt
    (128, 255, 0),    # xanh vàng
    (0, 255, 128),    # xanh ngọc
    (200, 200, 0),    # cyan đậm
    (200, 0, 200),    # magenta đậm
]

class PreLabelPipeline:
    """Quản lý toàn bộ vòng đời pre-label + evaluation."""

    def __init__(self, cfg: PipelineConfig) -> None:
        self.cfg = cfg
        self.model_name = cfg.model_name()

        # Thư mục output
        self.prelabel_dir = cfg.output_dir / cfg.prelabel_subdir.format(
            model_name=self.model_name
        )
        self.output_dir = cfg.output_dir / cfg.output_subdir.format(
            model_name=self.model_name
        )
        self.preview_dir = cfg.output_dir / cfg.preview_subdir.format(
            model_name=self.model_name
        )
        self.log_path = cfg.output_dir / cfg.log_filename.format(
            model_name=self.model_name
        )

        self.log = Logger(self.log_path)
        self.errors: list[dict[str, Any]] = []

        # Model & data (khởi tạo sau)
        self.model = None
        self.image_paths: list[Path] = []
        self.total_images = 0
        self.gt_loader: Optional[BaseGtLoader] = None
        self.image_root: Optional[Path] = None
        self.missing_gt_count: int = 0

    # ------------------------------------------------------------------ #
    #  Khởi tạo
    # ------------------------------------------------------------------ #
    def prepare(self) -> None:
        """Kiểm tra dependencies, giải nén input, tạo thư mục output."""
        self.log.info("Bắt đầu kiểm tra môi trường...")

        self._check_dependencies()
        self._prepare_directories()

        # Giải nén / xác định ảnh
        temp = Path(self.cfg.temp_dir) if self.cfg.temp_dir else Path(
            tempfile.mkdtemp(prefix="prelabel_")
        )
        image_root = resolve_input(self.cfg.input_path, temp)
        self.image_paths = find_images(image_root)
        self.image_root = image_root
        self.total_images = len(self.image_paths)

            # Load GT loader
        if self.cfg.gt_path is not None:
            self.gt_loader = build_gt_loader(
                self.cfg.gt_path,
                self.cfg.ann_format,
                class_map=self.cfg.class_map,
                geometry_filter=self.cfg.gt_geometry,
            )
            self.log.ok(
                f"GT loader: {type(self.gt_loader).__name__} | "
                f"geometry={self.cfg.gt_geometry}"
            )
            # Cảnh báo nếu không phải detection thuần
            if set(self.cfg.gt_geometry) - {"rectangle"}:
                self.log.warning(
                    "Đang dùng GT có polygon/line (đã convert sang bbox). "
                    "mAP/correction sẽ KHÔNG công bằng nếu model không được "
                    "train cho các class này (drivable_area, lane...). "
                    "Chỉ số nên dùng để tham khảo."
                )
        else:
            self.log.warning("Không có --gt → mAP và correction_rate = 0.")

        self._load_model()
        if self.gt_loader is not None:
            self._sync_class_map_with_model()

    def _check_dependencies(self) -> None:
        """Kiểm tra package thiết yếu, báo lỗi rõ ràng nếu thiếu."""
        required = {
            "torch": "torch",
            "torchvision": "torchvision",
            "torchmetrics": "torchmetrics[detection]",
            "cv2": "opencv-python",
            "numpy": "numpy",
        }
        missing = []
        for mod, pkg in required.items():
            try:
                __import__(mod)
            except ImportError:
                missing.append(pkg)

        if missing:
            raise ImportError(
                "Thiếu package: " + ", ".join(missing) + "\n"
                "Cài đặt bằng: pip install " + " ".join(missing)
            )

        # Framework-specific
        if self.cfg.framework == "ultralytics":
            try:
                import ultralytics  # noqa: F401
            except ImportError:
                raise ImportError(
                    "Thiếu ultralytics. Cài: pip install ultralytics"
                )

        self.log.ok("Tất cả dependencies đã sẵn sàng.")

    def _prepare_directories(self) -> None:
        """Tạo thư mục output; cảnh báo nếu đã tồn tại."""
        for d in (self.prelabel_dir, self.output_dir, self.preview_dir):
            if d.exists():
                self.log.warning(f"Thư mục đã tồn tại, sẽ ghi đè: {d}")
            d.mkdir(parents=True, exist_ok=True)

    def _resolve_device(self) -> str:
        """Trả về device thực tế dùng được, fallback CPU nếu CUDA không khả dụng."""
        import torch
        requested = self.cfg.device
        if requested.startswith("cuda"):
            if not torch.cuda.is_available():
                self.log.warning(
                    f"Yêu cầu '{requested}' nhưng CUDA không khả dụng "
                    f"(torch={torch.__version__}, cuda_built={torch.version.cuda}). "
                    f"Fallback sang CPU — latency sẽ CAO hơn đáng kể."
                )
                return "cpu"
        return requested


    def _sync_class_map_with_model(self) -> None:
        """Map classTitle GT → model class ID, chỉ áp dụng cho Supervisely loader.

        An toàn với mọi loader khác (YOLO/COCO/VOC) — return sớm nếu không hỗ trợ.
        """
        if self.gt_loader is None:
            return

        # Chỉ SuperviselyGtLoader có 2 method này
        if not (hasattr(self.gt_loader, "scan_class_titles")
                and hasattr(self.gt_loader, "set_class_map")):
            return

        model_names = getattr(self.model, "names", None)
        if not model_names:
            self.log.warning(
                "Model không có attribute 'names' → giữ class map auto-sorted. "
                "Nếu dùng COCO pretrained với GT custom, hãy cung cấp --class-map."
            )
            return

        # Chuẩn hóa model.names về dict {name: id}
        if isinstance(model_names, dict):
            name_to_id = {v: k for k, v in model_names.items()}
        elif isinstance(model_names, (list, tuple)):
            name_to_id = {v: i for i, v in enumerate(model_names)}
        else:
            self.log.warning(f"Không hiểu kiểu model.names: {type(model_names)}")
            return

        gt_titles = self.gt_loader.scan_class_titles()
        matched = {t: name_to_id[t] for t in gt_titles if t in name_to_id}
        missing = gt_titles - set(matched.keys())

        if matched:
            self.gt_loader.set_class_map(matched)
            self.log.ok(f"Class map từ model.names: {matched}")

        if missing:
            self.log.warning(
                f"GT có class không khớp model → bỏ qua khi tính metric: "
                f"{sorted(missing)}. Model classes: {sorted(name_to_id.keys())}"
            )

    def _load_model(self) -> None:
        self.log.info(f"Loading model: {self.cfg.model_path}")
        device = self._resolve_device()
        self.cfg.device = device  # ghi lại để log/inference dùng cùng giá trị

        if self.cfg.framework == "ultralytics":
            from ultralytics import YOLO, RTDETR
            if "rtdetr" in Path(self.cfg.model_path).name.lower():
                self.model = RTDETR(self.cfg.model_path)
            else:
                self.model = YOLO(self.cfg.model_path)
            self.model.to(device)
            self.log.ok(f"Model loaded trên device={device}")
        else:
            raise NotImplementedError(self.cfg.framework)

    # ------------------------------------------------------------------ #
    #  Inference
    # ------------------------------------------------------------------ #
    def run(self) -> dict[str, Any]:
        t_start = time.perf_counter()

        eval_predictions: list[dict] = []
        eval_targets: list[dict] = []
        processed = 0
        failed = 0

        try:
            for idx, img_path in enumerate(self.image_paths, start=1):
                try:
                    pred, target = self._process_one(img_path)
                    processed += 1

                    has_gt = len(target["boxes"]) > 0
                    if has_gt or not self.cfg.gt_skip_missing:
                        eval_predictions.append(pred)
                        eval_targets.append(target)

                    if idx % max(1, self.total_images // 20) == 0 or idx == self.total_images:
                        self.log.progress(f"Đã xử lý {idx}/{self.total_images} ảnh")
                except Exception as exc:
                    failed += 1
                    self._record_error(img_path, exc)
                    continue
        except KeyboardInterrupt:
            self.log.warning("Ctrl+C — dừng graceful.")

        total_time = time.perf_counter() - t_start

        map_result = compute_map(
        eval_predictions,
        eval_targets,
        class_names=self._model_names_as_dict(),
    )
        latency_ms = compute_latency_ms(processed, total_time)
        correction_rate = compute_correction_rate(
            eval_predictions, eval_targets, self.cfg.correction_iou
        )

        # Log metric chính
        self.log.ok(
            f"mAP@0.5:0.95 = {map_result['mAP']:.4f} | "
            f"mAP@0.5 = {map_result['mAP_50']:.4f} | "
            f"mAP@0.75 = {map_result['mAP_75']:.4f}"
        )
        if map_result["AP_per_class"]:
            top = sorted(
                map_result["AP_per_class"].items(),
                key=lambda kv: kv[1], reverse=True,
            )
            self.log.info(
                f"AP per class (@0.5:0.95): "
                f"{dict(top[:10])}"
                + (f" ... (+{len(top) - 10} class)" if len(top) > 10 else "")
            )

        # Cảnh báo nếu mAP = 0 dù có prediction
        if (map_result["mAP"] == 0.0
                and map_result["num_evaluated_images"] > 0
                and len(eval_predictions) > 0):
            self.log.warning(
                "mAP = 0 dù có prediction. Kiểm tra: "
                "(1) class_map GT↔model đúng chưa? "
                "(2) conf threshold có quá cao? "
                "(3) box có IoU < 0.5 với GT không? "
                f"AP per class: {map_result['AP_per_class']}"
            )

        summary = {
            "model": self.cfg.model_path,
            "framework": self.cfg.framework,
            "total_images": self.total_images,
            "processed_images": processed,
            "failed_images": failed,
            "evaluated_images": len(eval_predictions),
            "missing_gt_images": self.missing_gt_count,

            # === mAP metrics ===
            "mAP": map_result["mAP"],                       # @0.5:0.95 (COCO)
            "mAP_50": map_result["mAP_50"],                 # @0.5 (VOC)
            "mAP_75": map_result["mAP_75"],                 # @0.75
            "mAP_primary_metric": map_result["primary_metric"],
            "mAP_iou_thresholds": map_result["iou_thresholds"],
            "AP_per_class": map_result["AP_per_class"],

            # === Khác ===
            "latency_ms": round(latency_ms, 2),
            "correction_rate": round(correction_rate, 4),
            "total_time_sec": round(total_time, 2),
            "gt_geometry": list(self.cfg.gt_geometry),
            "gt_stats": (
                getattr(self.gt_loader, "stats", None)
                if self.gt_loader else None
            ),
        }
        self._write_reports(summary, eval_predictions, eval_targets)
        self.log.ok(f"Hoàn tất. Summary: {summary}")
        return summary

    def _process_one(
        self, img_path: Path
    ) -> tuple[dict[str, torch.Tensor], dict[str, torch.Tensor]]:
        """Xử lý một ảnh: đọc, inference, lưu pre-label + preview."""
        img = self._safe_imread(img_path)
        if img is None:
            raise ValueError(f"Không đọc được ảnh: {img_path}")

        # Inference
        pred = self._infer(img)

        # Ground-truth (nếu có annotation)
        target = self._load_ground_truth(img_path)

        # Lưu pre-label (YOLO .txt)
        self._save_prelabel(img_path, pred)

        # Tạo preview
        self._save_preview(img, pred, img_path)

        return pred, target

    def _model_names_as_dict(self) -> Optional[dict[int, str]]:
        """Trả về {class_id: name} từ model.names, hoặc None nếu không có."""
        names = getattr(self.model, "names", None)
        if not names:
            return None
        if isinstance(names, dict):
            return {int(k): str(v) for k, v in names.items()}
        if isinstance(names, (list, tuple)):
            return {i: str(n) for i, n in enumerate(names)}
        return None

    def _class_name(self, class_id: int) -> str:
        """Map class ID → tên class từ model.names. Fallback: 'cls_<id>'."""
        names = getattr(self.model, "names", None)
        if not names:
            return f"cls_{class_id}"
        if isinstance(names, dict):
            return str(names.get(class_id, f"cls_{class_id}"))
        if isinstance(names, (list, tuple)):
            if 0 <= class_id < len(names):
                return str(names[class_id])
        return f"cls_{class_id}"


    def _infer(self, img: np.ndarray) -> dict[str, torch.Tensor]:
        """Chạy inference, trả về dict boxes/scores/labels (xyxy)."""
        if self.cfg.framework == "ultralytics":
            results = self.model.predict(
                img,
                conf=self.cfg.conf_threshold,
                iou=self.cfg.iou_threshold,
                device=self.cfg.device,
                verbose=False,
            )
            r = results[0]
            boxes = r.boxes.xyxy if r.boxes is not None else torch.empty((0, 4))
            scores = r.boxes.conf if r.boxes is not None else torch.empty(0)
            labels = r.boxes.cls.long() if r.boxes is not None else torch.empty(
                0, dtype=torch.long
            )
            return {"boxes": boxes.cpu(), "scores": scores.cpu(), "labels": labels.cpu()}

        raise NotImplementedError("Chỉ hỗ trợ ultralytics trong bản mẫu.")

    def _load_ground_truth(self, img_path: Path) -> dict[str, torch.Tensor]:
        """Load GT từ folder --gt. Trả về rỗng nếu không có (và log)."""
        if self.gt_loader is None:
            return {"boxes": torch.empty((0, 4)),
                    "labels": torch.empty(0, dtype=torch.long)}

        gt_path = self.gt_loader.resolve(img_path, self.image_root)
        if gt_path is None:
            self.missing_gt_count += 1
            return {"boxes": torch.empty((0, 4)),
                    "labels": torch.empty(0, dtype=torch.long)}
        return self.gt_loader.load(gt_path, img_path)

    def _load_yolo_gt(self, img_path: Path) -> dict[str, torch.Tensor]:
        """Load file .txt YOLO cùng tên (cxcywh chuẩn hóa)."""
        label_path = img_path.with_suffix(".txt")
        if not label_path.exists():
            return {
                "boxes": torch.empty((0, 4)),
                "labels": torch.empty(0, dtype=torch.long),
            }

        img = cv2.imread(str(img_path))
        h, w = img.shape[:2]
        rows = []
        for line in label_path.read_text().strip().splitlines():
            parts = line.split()
            if len(parts) != 5:
                continue
            cls, cx, cy, bw, bh = map(float, parts)
            rows.append([cls, cx * w, cy * h, bw * w, bh * h])

        if not rows:
            return {
                "boxes": torch.empty((0, 4)),
                "labels": torch.empty(0, dtype=torch.long),
            }

        arr = torch.tensor(rows, dtype=torch.float32)
        labels = arr[:, 0].long()
        cx, cy, bw, bh = arr[:, 1], arr[:, 2], arr[:, 3], arr[:, 4]
        boxes = torch.stack([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], dim=1)
        return {"boxes": boxes, "labels": labels}

    def _save_prelabel(self, img_path: Path, pred: dict[str, torch.Tensor]) -> None:
        """Lưu kết quả pre-label dưới dạng YOLO .txt."""
        rel = img_path.relative_to(self.image_paths[0].parent)
        out_path = self.prelabel_dir / rel.with_suffix(".txt")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        img = self._safe_imread(img_path)
        h, w = img.shape[:2]
        lines = []
        for box, score, label in zip(
            pred["boxes"], pred["scores"], pred["labels"]
        ):
            x1, y1, x2, y2 = box.tolist()
            cx = ((x1 + x2) / 2) / w
            cy = ((y1 + y2) / 2) / h
            bw = (x2 - x1) / w
            bh = (y2 - y1) / h
            lines.append(f"{int(label)} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")

        out_path.write_text("\n".join(lines), encoding="utf-8")

    def _safe_imwrite(self, path: Path, img: np.ndarray) -> None:
        """Ghi ảnh an toàn — hỗ trợ path Unicode/tiếng Việt trên Windows.

        cv2.imwrite() trả False thầm lặng (không raise) khi fail trên path Unicode,
        nên dùng imencode + tofile để kiểm soát lỗi rõ ràng.
        """
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Lấy extension từ path, mặc định .jpg nếu không có
            ext = path.suffix.lower() or ".jpg"
            ok, buf = cv2.imencode(ext, img)
            if not ok:
                raise IOError(f"cv2.imencode thất bại (ext={ext}): {path}")
            buf.tofile(str(path))
        except PermissionError as e:
            raise PermissionError(
                f"Không ghi được ảnh {path}. "
                f"Kiểm tra: (1) folder đang mở trong Explorer? "
                f"(2) file đang mở trong editor? (3) antivirus lock? "
                f"Lỗi gốc: {e}"
            )
        except OSError as e:
            raise OSError(f"Lỗi I/O khi ghi ảnh {path}: {e}")

    def _safe_imread(self, path: Path) -> np.ndarray:
        """Đọc ảnh an toàn — hỗ trợ path Unicode/tiếng Việt trên Windows."""
        try:
            data = np.fromfile(str(path), dtype=np.uint8)
            img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        except OSError as e:
            raise OSError(f"Lỗi I/O khi đọc ảnh {path}: {e}")
        if img is None:
            raise ValueError(f"Không decode được ảnh: {path}")
        return img


    def _save_preview(
    self, img: np.ndarray, pred: dict[str, torch.Tensor], img_path: Path
) -> None:
        """Vẽ box + 'class_name score' lên ảnh, lưu vào preview_dir."""
        vis = img.copy()
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 2
        text_thickness = 1

        for box, score, label in zip(
            pred["boxes"], pred["scores"], pred["labels"]
        ):
            x1, y1, x2, y2 = map(int, box.tolist())
            cls_id = int(label.item())
            cls_name = self._class_name(cls_id)
            score_val = float(score.item())

            # Màu cố định theo class (mỗi class 1 màu, ổn định giữa các ảnh)
            color = _CLASS_PALETTE[cls_id % len(_CLASS_PALETTE)]

            # Box
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, thickness)

            # Label: "car 0.85"
            text = f"{cls_name} {score_val:.2f}"
            (tw, th), baseline = cv2.getTextSize(
                text, font, font_scale, text_thickness
            )
            y_text = max(y1 - 4, th + 4)

            # Nền màu để dễ đọc trên mọi background
            cv2.rectangle(
                vis,
                (x1, y_text - th - baseline),
                (x1 + tw + 4, y_text + baseline),
                color, -1,
            )
            # Chữ trắng trên nền màu
            cv2.putText(
                vis, text, (x1 + 2, y_text - 2),
                font, font_scale, (255, 255, 255), text_thickness, cv2.LINE_AA,
            )

        out_path = self.preview_dir / img_path.name
        self._safe_imwrite(out_path, vis)

    # ------------------------------------------------------------------ #
    #  Error handling & báo cáo
    # ------------------------------------------------------------------ #
    def _record_error(self, img_path: Path, exc: Exception) -> None:
        """Ghi lỗi vào danh sách và log."""
        tb = traceback.format_exc()
        entry = {
            "file": str(img_path),
            "error": repr(exc),
            "traceback": tb,
        }
        self.errors.append(entry)
        self.log.error(f"{img_path.name} — {exc!r}")

    def _write_reports(
        self,
        summary: dict[str, Any],
        all_predictions: list[dict[str, torch.Tensor]],
        all_targets: list[dict[str, torch.Tensor]],
    ) -> None:
        """Ghi summary.json, report.json, error_report.json."""
        out = self.cfg.output_dir

        write_json(out / "summary.json", summary)

        report = {
            "summary": summary,
            "per_image": {
                "num_predictions": [
                    len(p["boxes"]) for p in all_predictions
                ],
                "num_ground_truths": [
                    len(t["boxes"]) for t in all_targets
                ],
            },
        }
        write_json(out / "report.json", report)

        write_json(out / "error_report.json", {"errors": self.errors})