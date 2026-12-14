"""Đọc GT đã chuẩn hóa sang YOLO và ánh xạ lớp theo ID của GT."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import torch

from utils import find_gt_yolo


def _empty_gt() -> dict[str, torch.Tensor]:
    return {"boxes": torch.empty((0, 4)), "labels": torch.empty(0, dtype=torch.long)}


def _cxcywh_norm_to_xyxy(rows, w, h):
    if not rows:
        return _empty_gt()
    arr = torch.tensor(rows, dtype=torch.float32)
    labels = arr[:, 0].long()
    cx, cy, bw, bh = arr[:, 1] * w, arr[:, 2] * h, arr[:, 3] * w, arr[:, 4] * h
    boxes = torch.stack(
        [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], dim=1)
    return {"boxes": boxes, "labels": labels}


class YoloGtLoader:
    def __init__(self, gt_root: Path) -> None:
        self.gt_root = gt_root
        self.stats: dict[str, int] = {
            "kept": 0, "filtered_geometry": 0,
            "degenerate": 0, "unknown_class": 0,
        }

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        return find_gt_yolo(image_path, image_root, self.gt_root)

    def load(self, gt_path: Path, shape: tuple[int, int]) -> dict[str, torch.Tensor]:
        rows: list[list[float]] = []
        for line in gt_path.read_text(encoding="utf-8").strip().splitlines():
            parts = line.split()
            if len(parts) != 5:
                self.stats["degenerate"] += 1
                continue
            rows.append(list(map(float, parts)))
        h, w = shape
        self.stats["kept"] += len(rows)
        return _cxcywh_norm_to_xyxy(rows, w, h)


def model_candidates(model_names):
    candidates: dict[str, list[int]] = {}
    for mid, name in model_names.items():
        candidates.setdefault(name.strip().casefold(), []).append(mid)
    return candidates


def map_classes_to_model(
    gt_class_names: list[str],
    model_names: dict[int, str],
    explicit_map: Optional[dict[str, int]] = None,
    scope: Optional[set[int]] = None,
) -> dict[int, int]:
    """Hàm DUY NHẤT map gt_idx → model_id.
    Ưu tiên explicit_map; sau đó match không phân biệt hoa thường với model_names.
    """
    overrides = explicit_map or {}
    invalid = set(overrides) - set(gt_class_names)
    if invalid:
        raise ValueError(f"Unknown GT classes in mapping: {sorted(invalid)}")
    candidates = model_candidates(model_names)
    mapping: dict[int, int] = {}
    used: set[int] = set()
    for gid, name in enumerate(gt_class_names):
        if scope is not None and gid not in scope:
            continue
        ids = candidates.get(name.strip().casefold(), [])
        if name in overrides:
            mid = overrides[name]
        elif len(ids) == 1:
            mid = ids[0]
        elif ids:
            raise ValueError(f"Ambiguous model class for {name}: {ids}")
        else:
            continue
        if type(mid) is not int or mid not in model_names or mid in used:
            raise ValueError(f"Invalid or duplicated model ID {mid} for {name}")
        mapping[gid] = mid
        used.add(mid)
    return mapping


def gt_scope(gt_names, classes):
    lookup = {name.strip().casefold(): i for i, name in enumerate(gt_names)}
    if len(lookup) != len(gt_names):
        raise ValueError("Duplicate GT class names")
    scope = set()
    for item in classes or gt_names:
        if type(item) not in (str, int):
            raise ValueError("GT class must be a name or integer ID")
        key = str(item).strip().casefold()
        if key in lookup:
            scope.add(lookup[key])
        elif key.isdecimal() and int(key) < len(gt_names):
            scope.add(int(key))
        else:
            raise ValueError(f"Unknown GT class: {item}")
    return scope


def resolve_gt_mapping(gt_names, model_names, classes, class_map):
    scope = gt_scope(gt_names, classes)
    mapping = map_classes_to_model(
        gt_names, model_names, class_map, scope)
    missing = [gt_names[i] for i in sorted(scope - mapping.keys())]
    if missing or not scope:
        raise ValueError(f"Map GT classes or select a narrower class scope: {missing}")
    return mapping
