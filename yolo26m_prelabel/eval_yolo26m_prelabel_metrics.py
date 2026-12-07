import json
import random
import time
from collections import defaultdict
from pathlib import Path

from ultralytics import YOLO

# ===================== CẤU HÌNH =====================
BASE_DIR = Path(__file__).resolve().parent
IMG_DIR = Path(r"C:\Users\Admin\Desktop\yolo26m\bdd100k_images\val\img")
ANN_DIR = Path(r"C:\Users\Admin\Desktop\yolo26m\bdd100k_images\val\ann")
MODEL_NAME = "yolo26m"
MODEL_WEIGHTS = "yolo26m.pt"
SAMPLE_SIZE = 50
SEED = 42
CONF_THRESHOLD = 0.25
IOU_THRESHOLD = 0.5
IMG_SIZE = 640
WARMUP_RUNS = 3
# ====================================================

COCO_TO_BDD = {
    "person": "pedestrian",
    "bicycle": "bike",
    "car": "car",
    "motorcycle": "motor",
    "bus": "bus",
    "truck": "truck",
    "traffic light": "traffic light",
    "stop sign": "traffic sign",
}
EVAL_CLASSES = set(COCO_TO_BDD.values())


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
        if cls_name == "rider":
            cls_name = "pedestrian"
        if cls_name not in EVAL_CLASSES:
            continue
        pts = obj.get("points", {}).get("exterior", [])
        if len(pts) >= 2:
            xs = [float(p[0]) for p in pts]
            ys = [float(p[1]) for p in pts]
            gts.append((cls_name, [min(xs), min(ys), max(xs), max(ys)]))
    return gts


def compute_iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    inter = max(0.0, xB - xA) * max(0.0, yB - yA)
    areaA = max(0.0, boxA[2] - boxA[0]) * max(0.0, boxA[3] - boxA[1])
    areaB = max(0.0, boxB[2] - boxB[0]) * max(0.0, boxB[3] - boxB[1])
    union = areaA + areaB - inter
    return inter / union if union > 0 else 0.0


def compute_ap(recalls, precisions):
    mrec = [0.0] + recalls + [1.0]
    mpre = [0.0] + precisions + [0.0]
    for i in range(len(mpre) - 1, 0, -1):
        mpre[i - 1] = max(mpre[i - 1], mpre[i])
    ap = 0.0
    for i in range(1, len(mrec)):
        if mrec[i] != mrec[i - 1]:
            ap += (mrec[i] - mrec[i - 1]) * mpre[i]
    return ap


def find_ann_file(img_path: Path) -> Path:
    # DatasetNinja thường lưu <tên_ảnh.jpg>.json, đôi khi lưu <tên_ảnh>.json
    cand1 = ANN_DIR / f"{img_path.name}.json"
    if cand1.exists():
        return cand1
    cand2 = ANN_DIR / f"{img_path.stem}.json"
    if cand2.exists():
        return cand2
    matches = list(ANN_DIR.rglob(f"{img_path.stem}*.json"))
    return matches[0] if matches else cand1


def main():
    all_images = sorted(p for p in IMG_DIR.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not all_images:
        raise FileNotFoundError(f"Không tìm thấy ảnh trong {IMG_DIR}")

    random.seed(SEED)
    sampled_images = random.sample(all_images, k=min(SAMPLE_SIZE, len(all_images)))

    model = YOLO(MODEL_WEIGHTS)

    for _ in range(WARMUP_RUNS):
        model.predict(source=str(sampled_images[0]), conf=CONF_THRESHOLD,
                      imgsz=IMG_SIZE, verbose=False)

    preds_by_cls = defaultdict(list)
    gts_by_cls_img = defaultdict(lambda: defaultdict(list))

    total_infer_ms = 0.0
    total_gt_boxes = 0
    total_tp = total_fp = total_fn = 0
    missing_ann_count = 0

    for img_path in sampled_images:
        ann_path = find_ann_file(img_path)
        if not ann_path.exists():
            missing_ann_count += 1

        gts = load_bdd_gt(ann_path)
        for cls_name, box in gts:
            gts_by_cls_img[cls_name][img_path.name].append(box)
        total_gt_boxes += len(gts)

        t0 = time.perf_counter()
        res = model.predict(source=str(img_path), conf=CONF_THRESHOLD,
                            imgsz=IMG_SIZE, verbose=False)[0]
        total_infer_ms += (time.perf_counter() - t0) * 1000.0

        img_preds = []
        if res.boxes is not None:
            for b, c, conf in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(), res.boxes.conf.tolist()):
                raw_name = model.names[int(c)]
                if raw_name in COCO_TO_BDD:
                    mapped_cls = COCO_TO_BDD[raw_name]
                    preds_by_cls[mapped_cls].append((conf, img_path.name, b))
                    img_preds.append((mapped_cls, conf, b))

        matched_gt = set()
        img_preds.sort(key=lambda x: x[1], reverse=True)
        for p_cls, _, p_box in img_preds:
            best_iou, best_idx = 0.0, -1
            for idx, (g_cls, g_box) in enumerate(gts):
                if idx in matched_gt or g_cls != p_cls:
                    continue
                iou = compute_iou(p_box, g_box)
                if iou > best_iou:
                    best_iou, best_idx = iou, idx
            if best_iou >= IOU_THRESHOLD and best_idx != -1:
                matched_gt.add(best_idx)
                total_tp += 1
            else:
                total_fp += 1
        total_fn += len(gts) - len(matched_gt)

    # ---------- AP@0.5 theo từng lớp ----------
    aps = {}
    for cls_name in sorted(EVAL_CLASSES):
        preds = sorted(preds_by_cls[cls_name], key=lambda x: x[0], reverse=True)
        npos = sum(len(boxes) for boxes in gts_by_cls_img[cls_name].values())
        if npos == 0:
            continue

        matched_flags = {img: [False] * len(boxes) for img, boxes in gts_by_cls_img[cls_name].items()}
        tp_list, fp_list = [], []

        for conf, img_name, p_box in preds:
            gt_boxes = gts_by_cls_img[cls_name].get(img_name, [])
            best_iou, best_j = 0.0, -1
            for j, g_box in enumerate(gt_boxes):
                if matched_flags[img_name][j]:
                    continue
                iou = compute_iou(p_box, g_box)
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_iou >= IOU_THRESHOLD and best_j != -1:
                matched_flags[img_name][best_j] = True
                tp_list.append(1)
                fp_list.append(0)
            else:
                tp_list.append(0)
                fp_list.append(1)

        cum_tp = cum_fp = 0
        recalls, precisions = [], []
        for t, f in zip(tp_list, fp_list):
            cum_tp += t
            cum_fp += f
            recalls.append(cum_tp / npos)
            precisions.append(cum_tp / (cum_tp + cum_fp))

        aps[cls_name] = round(compute_ap(recalls, precisions), 4)

    map50 = round(sum(aps.values()) / len(aps), 4) if aps else 0.0
    correction_rate = round((total_fp + total_fn) / total_gt_boxes, 4) if total_gt_boxes > 0 else 0.0
    avg_latency_ms = round(total_infer_ms / len(sampled_images), 2)

    report = {
        "model": MODEL_WEIGHTS,
        "sample_size": len(sampled_images),
        "missing_ann_files": missing_ann_count,
        "iou_threshold": IOU_THRESHOLD,
        "conf_threshold": CONF_THRESHOLD,
        "avg_latency_ms": avg_latency_ms,
        "mAP_50": map50,
        "AP_per_class": aps,
        "total_gt_boxes": total_gt_boxes,
        "TP_matched": total_tp,
        "FP_to_delete_or_fix": total_fp,
        "FN_to_add": total_fn,
        "estimated_correction_rate": correction_rate,
        "estimated_correction_rate_pct": f"{round(correction_rate * 100, 2)}%",
    }

    report_path = BASE_DIR / "eval_metrics_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
