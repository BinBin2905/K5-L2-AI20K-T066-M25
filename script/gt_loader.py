"""Load GT. 3 loader COCO/VOC/Supervisely vẫn được giữ (backend có thể import),
nhưng pipeline chỉ dùng YoloGtLoader sau khi convert. Thêm map_classes_to_model()."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import torch

from utils import safe_imread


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


def _image_size(image_path: Path) -> tuple[int, int]:
    img = safe_imread(image_path)
    if img is None:
        raise ValueError(f"Không đọc được ảnh: {image_path}")
    h, w = img.shape[:2]
    return w, h


class BaseGtLoader(ABC):
    def __init__(self, gt_root: Path) -> None:
        self.gt_root = gt_root
        self.stats: dict[str, int] = {
            "kept": 0, "filtered_geometry": 0,
            "degenerate": 0, "unknown_class": 0,
        }

    @abstractmethod
    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]: ...

    @abstractmethod
    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]: ...


class SuperviselyGtLoader(BaseGtLoader):
    def __init__(self, gt_root: Path, class_map: Optional[dict[str, int]] = None,
                 geometry_filter: tuple[str, ...] = ("rectangle",),
                 min_box_area: float = 1.0) -> None:
        super().__init__(gt_root)
        self._class_map = class_map or {}
        self._geometry_filter = set(geometry_filter)
        self._min_box_area = min_box_area
        self._scanned: Optional[set[str]] = None

    def scan_class_titles(self) -> set[str]:
        if self._scanned is not None:
            return self._scanned
        titles: set[str] = set()
        for p in self.gt_root.rglob("*.json"):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            for o in d.get("objects", []):
                if o.get("geometryType") in self._geometry_filter:
                    titles.add(o.get("classTitle", ""))
        self._scanned = titles
        return titles

    def set_class_map(self, cmap: dict[str, int]) -> None:
        self._class_map = cmap
        self._scanned = None

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        try:
            rel = image_path.relative_to(image_root)
            for name in (rel.name + ".json", rel.stem + ".json"):
                c = self.gt_root / rel.parent / name
                if c.exists(): return c
        except ValueError:
            pass
        for name in (image_path.name + ".json", image_path.stem + ".json"):
            c = self.gt_root / name
            if c.exists(): return c
        return None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        data = json.loads(gt_path.read_text(encoding="utf-8"))
        cmap = self._class_map or {
            t: i for i, t in enumerate(sorted(self.scan_class_titles()))
        }
        boxes, labels = [], []
        for obj in data.get("objects", []):
            geom = obj.get("geometryType")
            if geom not in self._geometry_filter:
                self.stats["filtered_geometry"] += 1; continue
            title = obj.get("classTitle", "")
            if title not in cmap:
                self.stats["unknown_class"] += 1; continue
            ext = obj.get("points", {}).get("exterior", [])
            if not ext:
                self.stats["degenerate"] += 1; continue
            xs = [float(p[0]) for p in ext]; ys = [float(p[1]) for p in ext]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
            w, h = x2 - x1, y2 - y1
            if w <= 0 or h <= 0 or w * h < self._min_box_area:
                self.stats["degenerate"] += 1; continue
            boxes.append([x1, y1, x2, y2]); labels.append(cmap[title])
            self.stats["kept"] += 1
        if not boxes: return _empty_gt()
        return {"boxes": torch.tensor(boxes, dtype=torch.float32),
                "labels": torch.tensor(labels, dtype=torch.long)}


class YoloGtLoader(BaseGtLoader):
    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        try:
            rel = image_path.relative_to(image_root)
            c = self.gt_root / rel.with_suffix(".txt")
            if c.exists(): return c
        except ValueError:
            pass
        c = self.gt_root / (image_path.stem + ".txt")
        return c if c.exists() else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        rows: list[list[float]] = []
        for line in gt_path.read_text(encoding="utf-8").strip().splitlines():
            parts = line.split()
            if len(parts) != 5:
                self.stats["degenerate"] += 1; continue
            rows.append(list(map(float, parts)))
        w, h = _image_size(image_path)
        r = _cxcywh_norm_to_xyxy(rows, w, h)
        self.stats["kept"] += len(rows)
        return r


class CocoGtLoader(BaseGtLoader):
    def __init__(self, gt_root: Path) -> None:
        super().__init__(gt_root)
        if not gt_root.exists():
            raise FileNotFoundError(f"Không tìm thấy COCO JSON: {gt_root}")
        if gt_root.is_dir():
            raise IsADirectoryError(f"COCO phải là FILE .json: {gt_root}")
        with open(gt_root, encoding="utf-8") as f:
            data = json.load(f)
        self._imgs = {Path(i["file_name"]).name: i for i in data["images"]}
        self._anns: dict[int, list[dict]] = {}
        for a in data["annotations"]:
            self._anns.setdefault(a["image_id"], []).append(a)
        ids = sorted({c["id"] for c in data["categories"]})
        self._cat2idx = {cid: i for i, cid in enumerate(ids)}

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        return self.gt_root if image_path.name in self._imgs else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        info = self._imgs.get(image_path.name)
        if not info: return _empty_gt()
        anns = self._anns.get(info["id"], [])
        if not anns: return _empty_gt()
        boxes, labels = [], []
        for a in anns:
            x, y, w, h = a["bbox"]
            boxes.append([x, y, x + w, y + h])
            labels.append(self._cat2idx[a["category_id"]])
        self.stats["kept"] += len(boxes)
        return {"boxes": torch.tensor(boxes, dtype=torch.float32),
                "labels": torch.tensor(labels, dtype=torch.long)}


class VocGtLoader(BaseGtLoader):
    def __init__(self, gt_root: Path) -> None:
        super().__init__(gt_root)
        self._c2i: dict[str, int] = {}

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        try:
            rel = image_path.relative_to(image_root)
            c = self.gt_root / rel.with_suffix(".xml")
            if c.exists(): return c
        except ValueError:
            pass
        c = self.gt_root / (image_path.stem + ".xml")
        return c if c.exists() else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        root = ET.parse(gt_path).getroot()
        boxes, labels = [], []
        for obj in root.findall("object"):
            name = obj.findtext("name", default="")
            if name not in self._c2i:
                self._c2i[name] = len(self._c2i)
            bb = obj.find("bndbox")
            if bb is None: continue
            x1 = float(bb.findtext("xmin")); y1 = float(bb.findtext("ymin"))
            x2 = float(bb.findtext("xmax")); y2 = float(bb.findtext("ymax"))
            boxes.append([x1, y1, x2, y2]); labels.append(self._c2i[name])
        if not boxes: return _empty_gt()
        self.stats["kept"] += len(boxes)
        return {"boxes": torch.tensor(boxes, dtype=torch.float32),
                "labels": torch.tensor(labels, dtype=torch.long)}


def build_gt_loader(gt_path: Path, ann_format: str,
                    class_map: Optional[dict[str, int]] = None,
                    geometry_filter: tuple[str, ...] = ("rectangle",)) -> BaseGtLoader:
    if ann_format == "yolo":    return YoloGtLoader(gt_path)
    if ann_format == "coco":    return CocoGtLoader(gt_path)
    if ann_format == "voc":     return VocGtLoader(gt_path)
    if ann_format in ("supervisely", "datasetninja"):
        return SuperviselyGtLoader(gt_path, class_map=class_map,
                                   geometry_filter=geometry_filter)
    raise ValueError(f"Format GT không hỗ trợ: {ann_format}")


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
