import json
import logging
import threading
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import cv2
import torch

from config import PipelineConfig

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

DEFAULT_COCO_TO_BDD = {
    "person": "pedestrian",
    "bicycle": "bike",
    "car": "car",
    "motorcycle": "motor",
    "bus": "bus",
    "truck": "truck",
    "traffic light": "traffic light",
    "stop sign": "traffic sign",
}


def compute_iou(box_a: list[float], box_b: list[float]) -> float:
    x_a = max(box_a[0], box_b[0])
    y_a = max(box_a[1], box_b[1])
    x_b = min(box_a[2], box_b[2])
    y_b = min(box_a[3], box_b[3])
    inter = max(0.0, x_b - x_a) * max(0.0, y_b - y_a)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def compute_ap(recalls: list[float], precisions: list[float]) -> float:
    mrec = [0.0] + recalls + [1.0]
    mpre = [0.0] + precisions + [0.0]
    for i in range(len(mpre) - 1, 0, -1):
        mpre[i - 1] = max(mpre[i - 1], mpre[i])
    ap = 0.0
    for i in range(1, len(mrec)):
        if mrec[i] != mrec[i - 1]:
            ap += (mrec[i] - mrec[i - 1]) * mpre[i]
    return ap


class PreLabelPipeline:
    """Object detection pre-labeling & evaluation pipeline supporting RT-DETR and YOLO."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.warnings: list[str] = []
        self.counters: dict[str, int] = {
            "processed": 0,
            "failed": 0,
            "missing_gt": 0,
        }

    def _model_stem(self) -> str:
        return Path(self.config.model).stem

    def _setup_logger(self, log_path: Path) -> logging.Logger:
        logger = logging.getLogger(f"pipeline.{log_path.parent.name}.{time.time_ns()}")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(handler)
        return logger

    def _load_class_map(self) -> dict[str, int] | None:
        if not self.config.class_map_path:
            return None
        path = Path(self.config.class_map_path)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {str(k).strip().lower(): int(v) for k, v in data.items()}
        return None

    def _load_model(self, device: str, logger: logging.Logger):
        model_str = str(self.config.model)
        stem_lower = Path(model_str).stem.lower()
        if "rtdetr" not in stem_lower:
            raise NotImplementedError(f"Model '{model_str}' chưa được hỗ trợ; hiện chỉ hỗ trợ RT-DETR.")
        from ultralytics import RTDETR

        logger.info("Loading RTDETR model: %s on device=%s", model_str, device)
        return RTDETR(model_str)

    def _index_coco_gt(self, gt_file: Path) -> dict[str, list[tuple[str, list[float]]]]:
        with open(gt_file, "r", encoding="utf-8") as f:
            coco = json.load(f)
        cat_id_to_name = {c["id"]: str(c["name"]).strip().lower() for c in coco.get("categories", [])}
        img_id_to_name = {img["id"]: Path(img["file_name"]).name for img in coco.get("images", [])}
        gt_by_img: dict[str, list[tuple[str, list[float]]]] = defaultdict(list)
        for ann in coco.get("annotations", []):
            img_name = img_id_to_name.get(ann["image_id"])
            cls_name = cat_id_to_name.get(ann["category_id"])
            bbox = ann.get("bbox")
            if img_name and cls_name and bbox and len(bbox) == 4:
                x, y, w, h = [float(v) for v in bbox]
                gt_by_img[img_name].append((cls_name, [x, y, x + w, y + h]))
        return gt_by_img

    def _find_gt_file(self, gt_dir: Path, img_path: Path, ext: str) -> Path | None:
        cand1 = gt_dir / f"{img_path.name}{ext}"
        if cand1.exists():
            return cand1
        cand2 = gt_dir / f"{img_path.stem}{ext}"
        if cand2.exists():
            return cand2
        matches = list(gt_dir.rglob(f"{img_path.stem}*{ext}"))
        return matches[0] if matches else None

    def _load_image_gt(
        self,
        img_path: Path,
        img_w: int,
        img_h: int,
        ann_format: str,
        gt_path: Path,
        coco_index: dict[str, list[tuple[str, list[float]]]] | None,
        id_to_name: dict[int, str],
    ) -> tuple[bool, list[tuple[str, list[float]]]]:
        fmt = ann_format.lower()
        if fmt == "coco":
            if coco_index is None:
                return False, []
            if img_path.name in coco_index:
                return True, coco_index[img_path.name]
            return False, []

        if fmt in ("supervisely", "datasetninja"):
            ann_file = self._find_gt_file(gt_path, img_path, ".json")
            if not ann_file or not ann_file.exists():
                return False, []
            with open(ann_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            allowed_geom = set(self.config.gt_geometry or ["rectangle"])
            gts = []
            for obj in data.get("objects", []):
                if obj.get("geometryType") not in allowed_geom:
                    continue
                cls_name = str(obj.get("classTitle", "")).strip().lower()
                if cls_name == "rider":
                    cls_name = "pedestrian"
                pts = obj.get("points", {}).get("exterior", [])
                if len(pts) >= 2:
                    xs = [float(p[0]) for p in pts]
                    ys = [float(p[1]) for p in pts]
                    gts.append((cls_name, [min(xs), min(ys), max(xs), max(ys)]))
            return True, gts

        if fmt == "yolo":
            ann_file = self._find_gt_file(gt_path, img_path, ".txt")
            if not ann_file or not ann_file.exists():
                return False, []
            gts = []
            with open(ann_file, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    cls_id = int(float(parts[0]))
                    xc, yc, bw, bh = [float(x) for x in parts[1:5]]
                    x1 = (xc - bw / 2.0) * img_w
                    y1 = (yc - bh / 2.0) * img_h
                    x2 = (xc + bw / 2.0) * img_w
                    y2 = (yc + bh / 2.0) * img_h
                    cls_name = id_to_name.get(cls_id, str(cls_id)).lower()
                    gts.append((cls_name, [x1, y1, x2, y2]))
            return True, gts

        if fmt == "voc":
            ann_file = self._find_gt_file(gt_path, img_path, ".xml")
            if not ann_file or not ann_file.exists():
                return False, []
            tree = ET.parse(ann_file)
            root = tree.getroot()
            gts = []
            for obj in root.findall("object"):
                name_el = obj.find("name")
                bnd = obj.find("bndbox")
                if name_el is None or bnd is None:
                    continue
                cls_name = (name_el.text or "").strip().lower()
                xmin = float(bnd.findtext("xmin", "0"))
                ymin = float(bnd.findtext("ymin", "0"))
                xmax = float(bnd.findtext("xmax", "0"))
                ymax = float(bnd.findtext("ymax", "0"))
                gts.append((cls_name, [xmin, ymin, xmax, ymax]))
            return True, gts

        return False, []

    def _compute_ap_at_iou(
        self,
        preds_by_cls: dict[str, list[tuple[float, str, list[float]]]],
        gts_by_cls_img: dict[str, dict[str, list[list[float]]]],
        eval_classes: list[str],
        iou_thresh: float,
    ) -> tuple[dict[str, float], float]:
        aps: dict[str, float] = {}
        for cls_name in eval_classes:
            npos = sum(len(boxes) for boxes in gts_by_cls_img[cls_name].values())
            if npos == 0:
                continue
            preds = sorted(preds_by_cls.get(cls_name, []), key=lambda x: x[0], reverse=True)
            matched_flags = {
                img: [False] * len(boxes) for img, boxes in gts_by_cls_img[cls_name].items()
            }
            tp_list, fp_list = [], []
            for _conf, img_name, p_box in preds:
                gt_boxes = gts_by_cls_img[cls_name].get(img_name, [])
                best_iou, best_j = 0.0, -1
                for j, g_box in enumerate(gt_boxes):
                    if matched_flags[img_name][j]:
                        continue
                    iou = compute_iou(p_box, g_box)
                    if iou > best_iou:
                        best_iou, best_j = iou, j
                if best_iou >= iou_thresh and best_j != -1:
                    matched_flags[img_name][best_j] = True
                    tp_list.append(1)
                    fp_list.append(0)
                else:
                    tp_list.append(0)
                    fp_list.append(1)

            cum_tp, cum_fp = 0, 0
            recalls, precisions = [], []
            for t, f in zip(tp_list, fp_list):
                cum_tp += t
                cum_fp += f
                recalls.append(cum_tp / npos)
                precisions.append(cum_tp / (cum_tp + cum_fp))
            aps[cls_name] = round(compute_ap(recalls, precisions), 4)

        mean_ap = round(sum(aps.values()) / len(aps), 4) if aps else 0.0
        return aps, mean_ap

    def run(
        self,
        progress_cb: Callable[[int, int], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> dict[str, Any]:
        t_start = time.perf_counter()
        stem = self._model_stem()
        output_dir = Path(self.config.output_dir)
        out_json_dir = output_dir / f"{stem}_output"
        prelabel_dir = output_dir / f"{stem}_prelabel"
        preview_dir = output_dir / f"{stem}_preview_label"
        log_path = output_dir / f"{stem}_pipeline.log"

        out_json_dir.mkdir(parents=True, exist_ok=True)
        prelabel_dir.mkdir(parents=True, exist_ok=True)
        preview_dir.mkdir(parents=True, exist_ok=True)

        logger = self._setup_logger(log_path)
        logger.info("Starting PreLabelPipeline for model=%s", self.config.model)

        try:
            device = self.config.device
            if device.startswith("cuda") and not torch.cuda.is_available():
                device = "cpu"
                self.warnings.append("cuda_unavailable_fallback_cpu")
                logger.warning("CUDA not available; falling back to CPU.")

            images_dir = Path(self.config.images_dir)
            all_images = sorted(
                [p for p in images_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
            )
            total = len(all_images)
            logger.info("Found %d images in %s", total, images_dir)

            has_gt = self.config.gt_path is not None
            if not has_gt:
                self.warnings.append("no_gt")
                logger.warning("No GT provided; mAP and correction_rate will be 0.")

            class_map = self._load_class_map()
            id_to_name: dict[int, str] = {}
            if class_map:
                id_to_name = {v: k for k, v in class_map.items()}

            coco_index = None
            gt_path = Path(self.config.gt_path) if has_gt else None
            if has_gt and self.config.ann_format.lower() == "coco" and gt_path is not None:
                coco_index = self._index_coco_gt(gt_path)

            model = self._load_model(device, logger)
            model_names = {int(k): str(v).strip().lower() for k, v in model.names.items()}

            preds_by_cls: dict[str, list[tuple[float, str, list[float]]]] = defaultdict(list)
            gts_by_cls_img: dict[str, dict[str, list[list[float]]]] = defaultdict(lambda: defaultdict(list))

            per_image_records: list[dict[str, Any]] = []
            error_records: list[dict[str, Any]] = []
            total_infer_ms = 0.0
            total_gt_boxes = 0
            total_tp = 0
            total_fp = 0
            total_fn = 0
            gt_class_counts: dict[str, int] = defaultdict(int)

            for idx, img_path in enumerate(all_images, start=1):
                if cancel_event is not None and cancel_event.is_set():
                    logger.warning("Cancellation requested at image %d/%d", idx - 1, total)
                    break

                try:
                    img = cv2.imread(str(img_path))
                    if img is None:
                        raise ValueError(f"Cannot read image: {img_path.name}")
                    img_h, img_w = img.shape[:2]

                    gts: list[tuple[str, list[float]]] = []
                    gt_found = True
                    if has_gt and gt_path is not None:
                        gt_found, gts = self._load_image_gt(
                            img_path,
                            img_w,
                            img_h,
                            self.config.ann_format,
                            gt_path,
                            coco_index,
                            id_to_name,
                        )
                        if not gt_found:
                            self.counters["missing_gt"] += 1
                            error_records.append({
                                "image": img_path.name,
                                "type": "missing_gt",
                                "message": f"Missing GT for {img_path.name}",
                            })
                            if self.config.skip_missing_gt:
                                logger.info("Skipping %s (missing GT)", img_path.name)
                                self.counters["processed"] += 1
                                if progress_cb:
                                    progress_cb(idx, total)
                                continue

                    t0 = time.perf_counter()
                    results = model.predict(
                        source=str(img_path),
                        conf=self.config.conf_threshold,
                        iou=self.config.iou_threshold,
                        device=device,
                        verbose=False,
                    )
                    infer_ms = (time.perf_counter() - t0) * 1000.0
                    total_infer_ms += infer_ms

                    res = results[0]
                    prelabel_lines: list[str] = []
                    img_preds: list[tuple[str, float, list[float]]] = []

                    if res.boxes is not None and len(res.boxes) > 0:
                        for box_xyxy, cls_val, conf_val in zip(
                            res.boxes.xyxy.tolist(),
                            res.boxes.cls.tolist(),
                            res.boxes.conf.tolist(),
                        ):
                            cls_int = int(cls_val)
                            raw_name = model_names.get(cls_int, str(cls_int))
                            if class_map is not None:
                                mapped_name = raw_name
                            elif self.config.ann_format.lower() in ("supervisely", "datasetninja"):
                                mapped_name = DEFAULT_COCO_TO_BDD.get(raw_name, raw_name)
                            else:
                                mapped_name = raw_name

                            x1, y1, x2, y2 = box_xyxy
                            xc = ((x1 + x2) / 2.0) / img_w
                            yc = ((y1 + y2) / 2.0) / img_h
                            bw = (x2 - x1) / img_w
                            bh = (y2 - y1) / img_h
                            out_cls_id = class_map.get(mapped_name, cls_int) if class_map else cls_int
                            prelabel_lines.append(
                                f"{out_cls_id} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f} {conf_val:.4f}"
                            )

                            preds_by_cls[mapped_name].append((float(conf_val), img_path.name, box_xyxy))
                            img_preds.append((mapped_name, float(conf_val), box_xyxy))

                    # Save prelabel txt
                    prelabel_file = prelabel_dir / f"{img_path.stem}.txt"
                    prelabel_file.write_text("\n".join(prelabel_lines), encoding="utf-8")

                    # Save preview image
                    annotated = res.plot()
                    preview_file = preview_dir / f"{img_path.stem}.jpg"
                    cv2.imwrite(str(preview_file), annotated)

                    # Per-image GT matching for correction rate
                    img_tp = 0
                    img_fp = 0
                    img_fn = 0
                    if has_gt and gt_found:
                        for g_cls, g_box in gts:
                            gts_by_cls_img[g_cls][img_path.name].append(g_box)
                            gt_class_counts[g_cls] += 1
                        total_gt_boxes += len(gts)

                        matched_gt = set()
                        for p_cls, _conf, p_box in sorted(img_preds, key=lambda x: x[1], reverse=True):
                            best_iou = 0.0
                            best_j = -1
                            for j, (g_cls, g_box) in enumerate(gts):
                                if j in matched_gt or g_cls != p_cls:
                                    continue
                                iou = compute_iou(p_box, g_box)
                                if iou > best_iou:
                                    best_iou = iou
                                    best_j = j
                            if best_iou >= self.config.correction_iou and best_j != -1:
                                matched_gt.add(best_j)
                                img_tp += 1
                            else:
                                img_fp += 1
                        img_fn = len(gts) - len(matched_gt)
                        total_tp += img_tp
                        total_fp += img_fp
                        total_fn += img_fn

                    per_image_records.append({
                        "image": img_path.name,
                        "num_detections": len(img_preds),
                        "num_gt": len(gts),
                        "tp": img_tp,
                        "fp": img_fp,
                        "fn": img_fn,
                        "latency_ms": round(infer_ms, 2),
                    })
                    self.counters["processed"] += 1

                except Exception as exc:
                    self.counters["failed"] += 1
                    logger.exception("Failed processing %s: %s", img_path.name, exc)
                    error_records.append({
                        "image": img_path.name,
                        "type": "inference_error",
                        "message": str(exc),
                    })

                if progress_cb:
                    progress_cb(idx, total)

            processed_infer = len(per_image_records)
            avg_latency_ms = round(total_infer_ms / processed_infer, 2) if processed_infer > 0 else 0.0
            total_time_sec = round(time.perf_counter() - t_start, 2)

            if has_gt and total_gt_boxes > 0:
                eval_classes = sorted(gts_by_cls_img.keys())
                aps_50, map_50 = self._compute_ap_at_iou(preds_by_cls, gts_by_cls_img, eval_classes, 0.50)
                _, map_75 = self._compute_ap_at_iou(preds_by_cls, gts_by_cls_img, eval_classes, 0.75)
                iou_thresholds = [0.50 + 0.05 * k for k in range(10)]
                maps_all = [
                    self._compute_ap_at_iou(preds_by_cls, gts_by_cls_img, eval_classes, t)[1]
                    for t in iou_thresholds
                ]
                mean_ap = round(sum(maps_all) / len(maps_all), 4)
                correction_rate = round((total_fp + total_fn) / total_gt_boxes, 4)
            else:
                aps_50 = {}
                map_50 = 0.0
                map_75 = 0.0
                mean_ap = 0.0
                correction_rate = 0.0

            summary = {
                "mAP": mean_ap,
                "mAP_50": map_50,
                "mAP_75": map_75,
                "AP_per_class": aps_50,
                "latency_ms": avg_latency_ms,
                "correction_rate": correction_rate,
                "total_time_sec": total_time_sec,
                "gt_stats": {
                    "total_gt_boxes": total_gt_boxes,
                    "missing_gt_files": self.counters["missing_gt"],
                    "tp": total_tp,
                    "fp": total_fp,
                    "fn": total_fn,
                    "classes": dict(gt_class_counts),
                },
            }

            report = {
                "model": self.config.model,
                "processed": self.counters["processed"],
                "failed": self.counters["failed"],
                "per_image": per_image_records,
            }
            error_report = {"errors": error_records}

            (out_json_dir / "summary.json").write_text(
                json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (out_json_dir / "report.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (out_json_dir / "error_report.json").write_text(
                json.dumps(error_report, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            logger.info("Pipeline completed in %.2fs (mAP_50=%.4f)", total_time_sec, map_50)
            return summary
        finally:
            for h in list(logger.handlers):
                h.close()
                logger.removeHandler(h)
