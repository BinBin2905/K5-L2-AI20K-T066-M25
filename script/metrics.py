"""Tính mAP đa ngưỡng + AP per class, latency, correction rate."""

from __future__ import annotations

from typing import Optional

import torch
from torchmetrics.detection.mean_ap import MeanAveragePrecision


# 10 ngưỡng IoU chuẩn COCO cho mAP@0.5:0.95
IOU_THRESHOLDS_COCO: list[float] = [
    0.50, 0.55, 0.60, 0.65, 0.70,
    0.75, 0.80, 0.85, 0.90, 0.95,
]

def _normalize_to_list(x) -> list:
    """Chuẩn hóa tensor/list/scalar → list 1-D. An toàn với mọi shape."""
    if x is None:
        return []
    if isinstance(x, torch.Tensor):
        if x.numel() == 0:
            return []
        if x.dim() == 0:          # scalar tensor
            return [x.item()]
        return x.flatten().tolist()
    if isinstance(x, (list, tuple)):
        return list(x)
    if isinstance(x, (int, float)):
        return [x]                # scalar float/int
    return []

def compute_map(
    predictions: list[dict[str, torch.Tensor]],
    targets: list[dict[str, torch.Tensor]],
    class_names: Optional[dict[int, str]] = None,
) -> dict:
    """Tính AP và mAP theo chuẩn COCO (xem docstring cũ)."""
    if not predictions:
        return _empty_map_result()

    # Thử extended_summary để có per-class AP
    try:
        metric = MeanAveragePrecision(
            box_format="xyxy",
            iou_thresholds=IOU_THRESHOLDS_COCO,
            extended_summary=True,
        )
        metric.update(predictions, targets)
        result = metric.compute()
    except (TypeError, RuntimeError):
        # Fallback torchmetrics cũ
        metric = MeanAveragePrecision(
            box_format="xyxy",
            iou_thresholds=IOU_THRESHOLDS_COCO,
        )
        metric.update(predictions, targets)
        result = metric.compute()

    map_all = float(result["map"].item())
    map_50 = float(result["map_50"].item())
    map_75 = float(result["map_75"].item())

    # --- AP per class: defensive, không fail pipeline nếu shape lạ ---
    ap_per_class: dict[str, float] = {}
    try:
        classes_raw = result.get("classes")
        ap_raw = result.get("map_per_class")
        if classes_raw is not None and ap_raw is not None:
            class_ids = _normalize_to_list(classes_raw)
            ap_values = _normalize_to_list(ap_raw)

            if len(class_ids) != len(ap_values):
                class_ids, ap_values = [], []

            for cid, ap in zip(class_ids, ap_values):
                ap_float = float(ap)
                if ap_float < 0:
                    continue
                cid_int = int(cid)
                name = (class_names or {}).get(cid_int, f"cls_{cid_int}")
                ap_per_class[name] = round(ap_float, 4)
    except Exception:
        ap_per_class = {}

    return {
        "primary_metric": "mAP@0.5:0.95",
        "iou_thresholds": IOU_THRESHOLDS_COCO,
        "mAP": round(map_all, 4),
        "mAP_50": round(map_50, 4),
        "mAP_75": round(map_75, 4),
        "AP_per_class": ap_per_class,
        "num_evaluated_images": len(predictions),
    }


def _empty_map_result() -> dict:
    return {
        "primary_metric": "mAP@0.5:0.95",
        "iou_thresholds": IOU_THRESHOLDS_COCO,
        "mAP": 0.0,
        "mAP_50": 0.0,
        "mAP_75": 0.0,
        "AP_per_class": {},
        "num_evaluated_images": 0,
    }


def compute_latency_ms(total_images: int, total_sec: float) -> float:
    """Latency trung bình mỗi ảnh (ms)."""
    if total_images == 0:
        return 0.0
    return (total_sec / total_images) * 1000.0


def compute_correction_rate(
    all_predictions: list[dict[str, torch.Tensor]],
    all_targets: list[dict[str, torch.Tensor]],
    iou_threshold: float = 0.5,
) -> float:
    """Correction rate = tỷ lệ prediction KHÔNG khớp GT cùng class với IoU ≥ ngưỡng."""
    total_preds = 0
    correct_preds = 0

    for pred, target in zip(all_predictions, all_targets):
        pred_boxes = pred.get("boxes", torch.empty((0, 4)))
        pred_labels = pred.get("labels", torch.empty(0, dtype=torch.long))
        gt_boxes = target.get("boxes", torch.empty((0, 4)))
        gt_labels = target.get("labels", torch.empty(0, dtype=torch.long))

        total_preds += len(pred_boxes)

        if len(gt_boxes) == 0:
            continue

        iou = _box_iou(pred_boxes, gt_boxes)

        for i in range(len(pred_boxes)):
            same_class = gt_labels == pred_labels[i]
            if same_class.sum() == 0:
                continue
            iou_i = iou[i][same_class]
            if iou_i.max().item() >= iou_threshold:
                correct_preds += 1

    if total_preds == 0:
        return 0.0
    return 1.0 - (correct_preds / total_preds)


def _box_iou(boxes1: torch.Tensor, boxes2: torch.Tensor) -> torch.Tensor:
    """IoU giữa hai tập box (xyxy)."""
    if len(boxes1) == 0 or len(boxes2) == 0:
        return torch.zeros((len(boxes1), len(boxes2)))

    area1 = (boxes1[:, 2] - boxes1[:, 0]) * (boxes1[:, 3] - boxes1[:, 1])
    area2 = (boxes2[:, 2] - boxes2[:, 0]) * (boxes2[:, 3] - boxes2[:, 1])

    inter_x1 = torch.max(boxes1[:, None, 0], boxes2[None, :, 0])
    inter_y1 = torch.max(boxes1[:, None, 1], boxes2[None, :, 1])
    inter_x2 = torch.min(boxes1[:, None, 2], boxes2[None, :, 2])
    inter_y2 = torch.min(boxes1[:, None, 3], boxes2[None, :, 3])

    inter_w = (inter_x2 - inter_x1).clamp(min=0)
    inter_h = (inter_y2 - inter_y1).clamp(min=0)
    inter = inter_w * inter_h

    union = area1[:, None] + area2[None, :] - inter
    return inter / union.clamp(min=1e-6)