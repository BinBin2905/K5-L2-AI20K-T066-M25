from collections.abc import Mapping, Sequence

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
BDD_CLASSES = frozenset(DEFAULT_COCO_TO_BDD.values())


def compute_iou(box_a: Sequence[float], box_b: Sequence[float]) -> float:
    x_a = max(box_a[0], box_b[0])
    y_a = max(box_a[1], box_b[1])
    x_b = min(box_a[2], box_b[2])
    y_b = min(box_a[3], box_b[3])
    intersection = max(0.0, x_b - x_a) * max(0.0, y_b - y_a)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - intersection
    return intersection / union if union > 0 else 0.0


def compute_ap(recalls: Sequence[float], precisions: Sequence[float]) -> float:
    mrec = [0.0, *recalls, 1.0]
    mpre = [0.0, *precisions, 0.0]
    for idx in range(len(mpre) - 1, 0, -1):
        mpre[idx - 1] = max(mpre[idx - 1], mpre[idx])
    return sum(
        (mrec[idx] - mrec[idx - 1]) * mpre[idx]
        for idx in range(1, len(mrec))
        if mrec[idx] != mrec[idx - 1]
    )


def compute_ap_at_iou(
    preds_by_cls: Mapping[str, Sequence[tuple[float, str, Sequence[float]]]],
    gts_by_cls_img: Mapping[str, Mapping[str, Sequence[Sequence[float]]]],
    eval_classes: Sequence[str],
    iou_threshold: float,
) -> tuple[dict[str, float], float]:
    aps: dict[str, float] = {}
    for class_name in eval_classes:
        gt_by_image = gts_by_cls_img.get(class_name, {})
        num_gt = sum(len(boxes) for boxes in gt_by_image.values())
        if num_gt == 0:
            continue

        matched = {
            image: [False] * len(boxes)
            for image, boxes in gt_by_image.items()
        }
        true_positives: list[int] = []
        false_positives: list[int] = []
        detections = sorted(
            preds_by_cls.get(class_name, ()),
            key=lambda item: item[0],
            reverse=True,
        )
        for _confidence, image, pred_box in detections:
            gt_boxes = gt_by_image.get(image, ())
            best_iou = 0.0
            best_idx = -1
            for idx, gt_box in enumerate(gt_boxes):
                if matched[image][idx]:
                    continue
                overlap = compute_iou(pred_box, gt_box)
                if overlap > best_iou:
                    best_iou, best_idx = overlap, idx
            if best_idx >= 0 and best_iou >= iou_threshold:
                matched[image][best_idx] = True
                true_positives.append(1)
                false_positives.append(0)
            else:
                true_positives.append(0)
                false_positives.append(1)

        cumulative_tp = cumulative_fp = 0
        recalls: list[float] = []
        precisions: list[float] = []
        for true_positive, false_positive in zip(true_positives, false_positives):
            cumulative_tp += true_positive
            cumulative_fp += false_positive
            recalls.append(cumulative_tp / num_gt)
            precisions.append(cumulative_tp / (cumulative_tp + cumulative_fp))
        aps[class_name] = round(compute_ap(recalls, precisions), 4)

    mean_ap = round(sum(aps.values()) / len(aps), 4) if aps else 0.0
    return aps, mean_ap
