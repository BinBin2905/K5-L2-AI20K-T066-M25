import json
import os
import sys
from collections import defaultdict
from pathlib import Path

# ===================== CẤU HÌNH =====================
BASE_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = BASE_DIR.parent / "be" / "script"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from evaluation import BDD_CLASSES, DEFAULT_COCO_TO_BDD, compute_ap_at_iou, compute_iou

ANN_DIR = Path(
    os.getenv("RTDETR_ANN_DIR", r"C:\Users\Admin\Desktop\yolo26m\bdd100k_images\val\ann")
)
PREDICTIONS_FILE = BASE_DIR / "prelabel_predictions.json"
IOU_THRESHOLD = 0.5
# ====================================================


def load_bdd_gt(ann_path: Path):
    """Đọc ground truth bounding box (rectangle) từ file JSON DatasetNinja."""
    if not ann_path.exists():
        return []
    with open(ann_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    gts = []
    for obj in data.get("objects", []):
        if obj.get("geometryType") != "rectangle":
            continue
        cls_name = obj.get("classTitle", "").strip().lower()
        if cls_name in ("person", "rider"):
            cls_name = "pedestrian"
        if cls_name not in BDD_CLASSES:
            continue
        pts = obj.get("points", {}).get("exterior", [])
        if len(pts) >= 2:
            xs = [float(p[0]) for p in pts]
            ys = [float(p[1]) for p in pts]
            gts.append((cls_name, [min(xs), min(ys), max(xs), max(ys)]))
    return gts


def find_ann_file(ann_dir: Path, relative_path: str, image_name: str) -> Path:
    rel_path = Path(relative_path)
    candidates = [
        ann_dir / f"{relative_path}.json",
        ann_dir / rel_path.with_suffix(".json"),
        ann_dir / f"{image_name}.json",
        ann_dir / f"{Path(image_name).stem}.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    matches = list(ann_dir.rglob(f"{Path(image_name).stem}*.json"))
    return matches[0] if len(matches) == 1 else candidates[2]


def evaluate_cached_predictions(
    predictions_file: Path,
    ann_dir: Path,
    iou_threshold: float = IOU_THRESHOLD,
):
    """Evaluate the saved prelabel results; this function never loads or runs a model."""
    with open(predictions_file, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    image_records = manifest.get("images")
    if not isinstance(image_records, list) or not image_records:
        raise ValueError(f"Không có predictions trong {predictions_file}; hãy chạy prelabel trước.")

    preds_by_cls = defaultdict(list)
    gts_by_cls_img = defaultdict(lambda: defaultdict(list))
    total_infer_ms = 0.0
    total_gt_boxes = 0
    total_tp = total_fp = total_fn = 0
    missing_ann_count = 0

    for record in image_records:
        image_name = record["image_name"]
        relative_path = record.get("relative_path", image_name)
        ann_path = find_ann_file(ann_dir, relative_path, image_name)
        if not ann_path.is_file():
            missing_ann_count += 1

        gts = load_bdd_gt(ann_path)
        image_key = relative_path.replace("\\", "/")
        for cls_name, box in gts:
            gts_by_cls_img[cls_name][image_key].append(box)
        total_gt_boxes += len(gts)
        total_infer_ms += float(record.get("inference_time_ms", 0.0))

        image_predictions = []
        for detection in record.get("detections", []):
            raw_name = str(detection["class_name"]).strip().lower()
            if raw_name not in DEFAULT_COCO_TO_BDD:
                continue
            mapped_cls = DEFAULT_COCO_TO_BDD[raw_name]
            confidence = float(detection["confidence"])
            box = [float(value) for value in detection["box_xyxy"]]
            preds_by_cls[mapped_cls].append((confidence, image_key, box))
            image_predictions.append((mapped_cls, confidence, box))

        matched_gt = set()
        for pred_cls, _, pred_box in sorted(image_predictions, key=lambda x: x[1], reverse=True):
            best_iou, best_idx = 0.0, -1
            for idx, (gt_cls, gt_box) in enumerate(gts):
                if idx in matched_gt or gt_cls != pred_cls:
                    continue
                overlap = compute_iou(pred_box, gt_box)
                if overlap > best_iou:
                    best_iou, best_idx = overlap, idx
            if best_iou >= iou_threshold and best_idx != -1:
                matched_gt.add(best_idx)
                total_tp += 1
            else:
                total_fp += 1
        total_fn += len(gts) - len(matched_gt)

    aps, map50 = compute_ap_at_iou(
        preds_by_cls,
        gts_by_cls_img,
        sorted(BDD_CLASSES),
        iou_threshold,
    )
    correction_rate = round((total_fp + total_fn) / total_gt_boxes, 4) if total_gt_boxes else 0.0
    avg_latency_ms = round(total_infer_ms / len(image_records), 2)

    return {
        "model": manifest.get("weights", manifest.get("model_name", "unknown")),
        "sample_size": len(image_records),
        "missing_ann_files": missing_ann_count,
        "iou_threshold": iou_threshold,
        "conf_threshold": manifest.get("conf_threshold"),
        "device": manifest.get("device"),
        "class_mapping": DEFAULT_COCO_TO_BDD,
        "avg_latency_ms": avg_latency_ms,
        "mAP_50": map50,
        "AP_per_class": aps,
        "total_gt_boxes": total_gt_boxes,
        "GT_boxes_per_class": {
            cls_name: sum(len(boxes) for boxes in images.values())
            for cls_name, images in sorted(gts_by_cls_img.items())
        },
        "TP_matched": total_tp,
        "FP_to_delete_or_fix": total_fp,
        "FN_to_add": total_fn,
        "estimated_correction_rate": correction_rate,
        "estimated_correction_rate_pct": f"{round(correction_rate * 100, 2)}%",
    }


def main():
    report = evaluate_cached_predictions(PREDICTIONS_FILE, ANN_DIR, IOU_THRESHOLD)
    report_path = BASE_DIR / "eval_metrics_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
