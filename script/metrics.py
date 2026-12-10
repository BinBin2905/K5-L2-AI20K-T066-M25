"""Tính AP/mAP, match, correction, confusion, threshold sweep, latency, env."""

from __future__ import annotations

import platform
import statistics
import sys
from typing import Optional

import torch
from torchmetrics.detection.mean_ap import MeanAveragePrecision

IOU_THRESHOLDS_COCO = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
LOC_IOU_MIN = 0.1


# ---------- IoU ----------
def _box_iou(b1: torch.Tensor, b2: torch.Tensor) -> torch.Tensor:
    if len(b1) == 0 or len(b2) == 0:
        return torch.zeros((len(b1), len(b2)))
    a1 = (b1[:, 2] - b1[:, 0]) * (b1[:, 3] - b1[:, 1])
    a2 = (b2[:, 2] - b2[:, 0]) * (b2[:, 3] - b2[:, 1])
    ix1 = torch.max(b1[:, None, 0], b2[None, :, 0])
    iy1 = torch.max(b1[:, None, 1], b2[None, :, 1])
    ix2 = torch.min(b1[:, None, 2], b2[None, :, 2])
    iy2 = torch.min(b1[:, None, 3], b2[None, :, 3])
    iw = (ix2 - ix1).clamp(min=0); ih = (iy2 - iy1).clamp(min=0)
    inter = iw * ih
    return inter / (a1[:, None] + a2[None, :] - inter).clamp(min=1e-6)


# ---------- mAP ----------
def compute_map(preds: list[dict], targets: list[dict],
                class_names: Optional[dict[int, str]] = None,
                per_class_ap50_75: bool = True) -> dict:
    if not preds:
        return _empty_map()
    try:
        metric = MeanAveragePrecision(
            box_format="xyxy", iou_thresholds=IOU_THRESHOLDS_COCO,
            class_metrics=True,
        )
    except TypeError:
        metric = MeanAveragePrecision(
            box_format="xyxy", iou_thresholds=IOU_THRESHOLDS_COCO)
    metric.update(preds, targets)
    r = metric.compute()

    out = {
        "mAP": _f(r, "map"), "mAP_50": _f(r, "map_50"), "mAP_75": _f(r, "map_75"),
        "mAP_small": _f(r, "map_small"),
        "mAP_medium": _f(r, "map_medium"),
        "mAP_large": _f(r, "map_large"),
        "AR_1": _f(r, "mar_1"), "AR_10": _f(r, "mar_10"), "AR_100": _f(r, "mar_100"),
        "num_evaluated_images": len(preds),
    }

    ap_per_class: dict[str, Optional[float]] = {}
    classes = r.get("classes")
    map_pc = r.get("map_per_class")
    if classes is not None and map_pc is not None:
        try:
            for cid, ap in zip(classes.tolist(), map_pc.tolist()):
                cid, ap = int(cid), float(ap)
                name = (class_names or {}).get(cid, f"cls_{cid}")
                ap_per_class[name] = None if ap < 0 else round(ap, 4)
        except Exception:
            pass

    # --- AP50/AP75 per class (A6) ---
    ap50_by_name: dict[str, Optional[float]] = {}
    ap75_by_name: dict[str, Optional[float]] = {}
    if per_class_ap50_75:
        for thr, sink in ((0.5, ap50_by_name), (0.75, ap75_by_name)):
            try:
                m = MeanAveragePrecision(
                    box_format="xyxy", iou_thresholds=[thr], class_metrics=True)
                m.update(preds, targets)
                rr = m.compute()
                cls, mp = rr.get("classes"), rr.get("map_per_class")
                if cls is not None and mp is not None:
                    for cid, ap in zip(cls.tolist(), mp.tolist()):
                        name = (class_names or {}).get(int(cid), f"cls_{cid}")
                        v = float(ap)
                        sink[name] = None if v < 0 else round(v, 4)
            except Exception:
                pass
        # đảm bảo mọi class có mặt trong ap_per_class đều xuất hiện
        for name in ap_per_class:
            ap50_by_name.setdefault(name, None)
            ap75_by_name.setdefault(name, None)

    out["AP_per_class"] = ap_per_class
    out["AP50_per_class"] = ap50_by_name
    out["AP75_per_class"] = ap75_by_name
    out["_raw_map_per_class"] = map_pc
    out["_raw_classes"] = classes
    return out


def _f(r: dict, k: str) -> Optional[float]:
    v = r.get(k)
    if v is None: return None
    try:
        x = float(v.item())
        if x != x or x < 0: return None
        return round(x, 4)
    except Exception:
        return None


def _empty_map() -> dict:
    return {"mAP": None, "mAP_50": None, "mAP_75": None,
            "mAP_small": None, "mAP_medium": None, "mAP_large": None,
            "AR_1": None, "AR_10": None, "AR_100": None,
            "AP_per_class": {}, "AP50_per_class": {}, "AP75_per_class": {},
            "num_evaluated_images": 0,
            "_raw_map_per_class": None, "_raw_classes": None}


# ---------- match_image ----------
def match_image(preds: dict, gts: dict, iou_threshold: float = 0.5
                ) -> dict[str, list]:
    """Ghép box theo 5 nhóm: tp, misclassified, mislocalized, fp, fn."""
    pb, pl, ps = preds["boxes"], preds["labels"], preds["scores"]
    gb, gl = gts["boxes"], gts["labels"]
    np_, ng_ = len(pb), len(gb)
    if np_ == 0 and ng_ == 0:
        return {"tp": [], "misclassified": [], "mislocalized": [], "fp": [], "fn": []}
    if np_ == 0:
        return {"tp": [], "misclassified": [], "mislocalized": [],
                "fp": [], "fn": list(range(ng_))}
    if ng_ == 0:
        return {"tp": [], "misclassified": [], "mislocalized": [],
                "fp": list(range(np_)), "fn": []}

    iou = _box_iou(pb, gb)  # (np, ng)
    order = ps.argsort(descending=True)
    matched_gt: set[int] = set()
    tp, mc, ml = [], [], []
    used = set()

    def _best(pi_int, same_class: bool, iou_lo: float, iou_hi: float):
        cand = [gi for gi in range(ng_) if gi not in matched_gt
                and (gl[gi] == pl[pi_int]) == same_class]
        if not cand: return None, -1.0
        best_gi, best_io = None, 0.0
        for gi in cand:
            v = float(iou[pi_int, gi])
            if v > best_io: best_io, best_gi = v, gi
        if best_gi is None or not (iou_lo <= best_io < iou_hi):
            return None, -1.0
        return best_gi, best_io

    for pi in order.tolist():
        if pi in used: continue
        gi, _ = _best(pi, True, iou_threshold, 1.01)
        if gi is not None:
            tp.append((pi, gi)); matched_gt.add(gi); used.add(pi)

    for pi in order.tolist():
        if pi in used: continue
        gi, _ = _best(pi, False, iou_threshold, 1.01)
        if gi is not None:
            mc.append((pi, gi)); matched_gt.add(gi); used.add(pi)

    for pi in order.tolist():
        if pi in used: continue
        gi, _ = _best(pi, True, LOC_IOU_MIN, iou_threshold)
        if gi is not None:
            ml.append((pi, gi)); matched_gt.add(gi); used.add(pi)

    fp = [pi for pi in order.tolist() if pi not in used]
    fn = [gi for gi in range(ng_) if gi not in matched_gt]
    return {"tp": tp, "misclassified": mc, "mislocalized": ml, "fp": fp, "fn": fn}


# ---------- Aggregates ----------
def aggregate_matches(matches: list[dict]) -> dict[str, int]:
    t = {"tp": 0, "misclassified": 0, "mislocalized": 0, "fp": 0, "fn": 0}
    for m in matches:
        for k in t:
            t[k] += len(m[k])
    return t


def detection_counts(agg: dict, num_gt: int, num_pred: int) -> dict:
    tp, mc, ml, fp, fn = (agg["tp"], agg["misclassified"],
                          agg["mislocalized"], agg["fp"], agg["fn"])
    p = tp / num_pred if num_pred > 0 else None
    r = tp / num_gt if num_gt > 0 else None
    f1 = (2 * p * r / (p + r)) if (p and r) else None
    return {"num_gt": num_gt, "num_pred": num_pred,
            "tp": tp, "misclassified": mc, "mislocalized": ml,
            "fp": fp, "fn": fn,
            "precision": p, "recall": r, "f1": f1}


def correction_block(agg, num_gt, num_pred,
                     per_image_correction_ops, num_images) -> dict:
    mc, ml, fp, fn = (agg["misclassified"], agg["mislocalized"],
                      agg["fp"], agg["fn"])
    total_ops = mc + ml + fp + fn
    rate = (total_ops / num_gt) if num_gt > 0 else None
    rate_pred = ((mc + ml + fp) / num_pred) if num_pred > 0 else None
    images_need = sum(1 for x in per_image_correction_ops if x > 0)
    img_rate = (images_need / num_images) if num_images > 0 else None
    return {
        "rate": rate,
        "ops": {"class_fix": mc, "box_fix": ml, "delete": fp, "add": fn},
        "rate_pred_based": rate_pred,
        "images_needing_correction": images_need,
        "image_correction_rate": img_rate,
    }


def confusion_matrix_block(matches, preds_all, targets_all,
                           class_ids_used: list[int]) -> dict:
    """Build confusion matrix COMPACT.

    class_ids_used: sorted list class id sẽ xuất hiện trong ma trận.
    Ma trận (K+1) × (K+1), hàng/cột cuối = background.
    Pair có class ngoài class_ids_used bị bỏ qua.
    """
    cid_to_idx = {cid: i for i, cid in enumerate(class_ids_used)}
    K = len(class_ids_used)
    bg = K
    mat = [[0] * (K + 1) for _ in range(K + 1)]

    for m, p, t in zip(matches, preds_all, targets_all):
        for pi, gi in m["tp"]:
            g = int(t["labels"][gi].item())
            if g in cid_to_idx:
                mat[cid_to_idx[g]][cid_to_idx[g]] += 1
        for pi, gi in m["misclassified"]:
            g = int(t["labels"][gi].item())
            p_ = int(p["labels"][pi].item())
            if g in cid_to_idx and p_ in cid_to_idx:
                mat[cid_to_idx[g]][cid_to_idx[p_]] += 1
        for pi, gi in m["mislocalized"]:
            g = int(t["labels"][gi].item())
            p_ = int(p["labels"][pi].item())
            if g in cid_to_idx:
                mat[cid_to_idx[g]][bg] += 1
            if p_ in cid_to_idx:
                mat[bg][cid_to_idx[p_]] += 1
        for pi in m["fp"]:
            p_ = int(p["labels"][pi].item())
            if p_ in cid_to_idx:
                mat[bg][cid_to_idx[p_]] += 1
        for gi in m["fn"]:
            g = int(t["labels"][gi].item())
            if g in cid_to_idx:
                mat[cid_to_idx[g]][bg] += 1

    return {
        "class_ids": list(class_ids_used),
        "matrix": mat,
        "bg_index": bg,
    }


def per_class_block(mat_info: dict, class_names: dict[int, str],
                    ap_raw_pc, ap_raw_classes,ap50_by_name=None, ap75_by_name=None) -> dict:
    """Per-class stats từ confusion matrix compact.

    - Class trong mat_info["class_ids"] → tính từ matrix.
    - AP lấy từ torchmetrics raw (null nếu class không có GT).
    """
    mat = mat_info["matrix"]
    bg = mat_info["bg_index"]
    class_ids = mat_info["class_ids"]
    K = len(class_ids)

    ap_map: dict[int, Optional[float]] = {}
    if ap_raw_pc is not None and ap_raw_classes is not None:
        try:
            for cid, ap in zip(ap_raw_classes.tolist(), ap_raw_pc.tolist()):
                cid_int = int(cid)
                ap_val = float(ap)
                ap_map[cid_int] = None if ap_val < 0 else round(ap_val, 4)
        except Exception:
            pass

    out: dict[str, dict] = {}
    for idx, cid in enumerate(class_ids):
        name = class_names.get(cid, f"cls_{cid}")
        row = sum(mat[idx])
        col = sum(mat[i][idx] for i in range(K + 1))
        tp = mat[idx][idx]
        fn = row - tp
        fp = col - tp
        p = tp / col if col > 0 else None
        r = tp / row if row > 0 else None
        f1 = (2 * p * r / (p + r)) if (p and r) else None
        out[name] = {
            "num_gt": row, "num_pred": col,
            "tp": tp, "fp": fp, "fn": fn,
            "precision": p, "recall": r, "f1": f1,
            "AP": ap_map.get(cid), "AP50": None, "AP75": None,
        }
        for name, entry in out.items():
            entry["AP50"] = (ap50_by_name or {}).get(name)
            entry["AP75"] = (ap75_by_name or {}).get(name)
    return out


def image_level_block(preds_list, targets_list) -> dict:
    tp = fn = fp = tn = 0
    for p, t in zip(preds_list, targets_list):
        has_gt = len(t["boxes"]) > 0
        has_pred = len(p["boxes"]) > 0
        if has_gt and has_pred:   tp += 1
        elif has_gt and not has_pred: fn += 1
        elif not has_gt and has_pred: fp += 1
        else: tn += 1
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn}


def threshold_sweep_block(preds_list, targets_list, matches,
                          num_gt: int) -> tuple[list[dict], Optional[float]]:
    ths = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    sweep = []
    best_f1, best_conf = -1.0, None
    for th in ths:
        tp = mc = ml = fp = 0
        for p, m in zip(preds_list, matches):
            conf = p["scores"]
            mask_ok = lambda pi: float(conf[pi]) >= th
            tp += sum(1 for pi, gi in m["tp"] if mask_ok(pi))
            mc += sum(1 for pi, gi in m["misclassified"] if mask_ok(pi))
            ml += sum(1 for pi, gi in m["mislocalized"] if mask_ok(pi))
            fp += sum(1 for pi in m["fp"] if mask_ok(pi))
        fn = num_gt - (tp + mc + ml)
        num_pred = tp + mc + ml + fp
        prec = tp / num_pred if num_pred > 0 else None
        rec = tp / num_gt if num_gt > 0 else None
        f1 = (2 * prec * rec / (prec + rec)) if (prec and rec) else None
        ops = mc + ml + fp + fn
        corr = (ops / num_gt) if num_gt > 0 else None
        sweep.append({"conf": th, "num_pred": num_pred,
                      "precision": prec, "recall": rec, "f1": f1,
                      "correction_rate": corr})
        if f1 is not None and f1 > best_f1:
            best_f1, best_conf = f1, th
    return sweep, best_conf


def latency_stats(samples: list[dict], warmup: int, eval_conf: float) -> dict:
    if not samples:
        return {"mean_ms": None, "median_ms": None, "p95_ms": None,
                "min_ms": None, "max_ms": None, "fps": None,
                "stages_ms": None, "num_samples": 0,
                "warmup_images": warmup, "eval_conf": eval_conf}
    total = [s.get("preprocess", 0) + s.get("inference", 0)
             + s.get("postprocess", 0) for s in samples]
    total.sort()
    n = len(total)
    mean = sum(total) / n
    p95 = total[max(0, int(0.95 * n) - 1)]
    stages = {}
    for k in ("preprocess", "inference", "postprocess"):
        v = [s.get(k, 0) for s in samples]
        stages[k] = sum(v) / len(v)
    return {
        "mean_ms": round(mean, 2),
        "median_ms": round(statistics.median(total), 2),
        "p95_ms": round(p95, 2),
        "min_ms": round(min(total), 2),
        "max_ms": round(max(total), 2),
        "fps": round(1000 / mean, 2) if mean > 0 else None,
        "stages_ms": {k: round(v, 2) for k, v in stages.items()},
        "num_samples": n,
        "warmup_images": warmup,
        "eval_conf": eval_conf,
    }


def environment_block() -> dict:
    try:
        import ultralytics
        ul = ultralytics.__version__
    except Exception:
        ul = None
    gpu = None
    try:
        if torch.cuda.is_available():
            gpu = torch.cuda.get_device_name(0)
    except Exception:
        pass
    return {"gpu_name": gpu, "torch": torch.__version__,
            "ultralytics": ul, "python": platform.python_version()}