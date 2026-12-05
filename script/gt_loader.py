"""Load ground-truth từ folder độc lập, hỗ trợ YOLO / COCO / VOC."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

import cv2
import torch


def _empty_gt() -> dict[str, torch.Tensor]:
    return {
        "boxes": torch.empty((0, 4)),
        "labels": torch.empty(0, dtype=torch.long),
    }


def _cxcywh_norm_to_xyxy(
    rows: list[list[float]], w: int, h: int
) -> dict[str, torch.Tensor]:
    if not rows:
        return _empty_gt()
    arr = torch.tensor(rows, dtype=torch.float32)
    labels = arr[:, 0].long()
    cx, cy, bw, bh = arr[:, 1] * w, arr[:, 2] * h, arr[:, 3] * w, arr[:, 4] * h
    boxes = torch.stack(
        [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], dim=1
    )
    return {"boxes": boxes, "labels": labels}


def _image_size(image_path: Path) -> tuple[int, int]:
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Không đọc được ảnh: {image_path}")
    h, w = img.shape[:2]
    return w, h





class BaseGtLoader(ABC):
    """Interface chung cho mọi format GT."""

    def __init__(self, gt_root: Path) -> None:
        self.gt_root = gt_root

    @abstractmethod
    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        """Trả về path GT tương ứng ảnh (None nếu không tìm thấy)."""

    @abstractmethod
    def load(
        self, gt_path: Path, image_path: Path
    ) -> dict[str, torch.Tensor]:
        """Load GT → dict boxes (xyxy), labels."""


class SuperviselyGtLoader(BaseGtLoader ):
    """
    Loader cho Supervisely / DatasetNinja.

    Args:
        geometry_filter: tuple các geometryType được coi là detection GT.
            - ("rectangle",)                      → chỉ bbox (mặc định, khuyến nghị)
            - ("rectangle", "polygon")            → bbox + polygon→bbox
            - ("rectangle", "polygon", "line")    → bao gồm cả line→bbox
        min_box_area: diện tích tối thiểu (px²) để giữ box. Line gần như
            thẳng đứng/ngang có thể tạo bbox diện tích ~0 → bỏ để tránh IoU lỗi.
    """

    def __init__(
        self,
        gt_root: Path,
        class_map: Optional[dict[str, int]] = None,
        geometry_filter: tuple[str, ...] = ("rectangle",),
        min_box_area: float = 1.0,
    ) -> None:
        super().__init__(gt_root)
        self._class_map: dict[str, int] = class_map or {}
        self._geometry_filter = set(geometry_filter)
        self._min_box_area = min_box_area
        self._auto_class_map: Optional[dict[str, int]] = None
        self._scanned_titles: Optional[set[str]] = None
        # Thống kê để log
        self.stats: dict[str, int] = {"kept": 0, "filtered_geometry": 0,
                                       "degenerate": 0, "unknown_class": 0}

    def scan_class_titles(self) -> set[str]:
        if self._scanned_titles is not None:
            return self._scanned_titles
        titles: set[str] = set()
        for p in self.gt_root.glob("*.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            for obj in data.get("objects", []):
                if obj.get("geometryType") in self._geometry_filter:
                    titles.add(obj.get("classTitle", ""))
        self._scanned_titles = titles
        return titles

    def set_class_map(self, class_map: dict[str, int]) -> None:
        self._class_map = class_map
        self._auto_class_map = None
        self._scanned_titles = None  # phải scan lại vì geometry filter có thể đổi

    def _get_auto_class_map(self) -> dict[str, int]:
        if self._auto_class_map is None:
            self._auto_class_map = {
                t: i for i, t in enumerate(sorted(self.scan_class_titles()))
            }
        return self._auto_class_map

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        try:
            rel = image_path.relative_to(image_root)
            for name in (rel.name + ".json", rel.stem + ".json"):
                c = self.gt_root / rel.parent / name
                if c.exists():
                    return c
        except ValueError:
            pass
        for name in (image_path.name + ".json", image_path.stem + ".json"):
            c = self.gt_root / name
            if c.exists():
                return c
        return None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        data = json.loads(gt_path.read_text(encoding="utf-8"))
        cmap = self._class_map or self._get_auto_class_map()

        boxes: list[list[float]] = []
        labels: list[int] = []

        for obj in data.get("objects", []):
            geom = obj.get("geometryType")
            if geom not in self._geometry_filter:
                self.stats["filtered_geometry"] += 1
                continue

            title = obj.get("classTitle", "")
            if title not in cmap:
                self.stats["unknown_class"] += 1
                continue

            exterior = obj.get("points", {}).get("exterior", [])
            if not exterior:
                self.stats["degenerate"] += 1
                continue

            xs = [float(p[0]) for p in exterior]
            ys = [float(p[1]) for p in exterior]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)

            w, h = x2 - x1, y2 - y1
            if w <= 0 or h <= 0 or (w * h) < self._min_box_area:
                self.stats["degenerate"] += 1
                continue

            boxes.append([x1, y1, x2, y2])
            labels.append(cmap[title])
            self.stats["kept"] += 1

        if not boxes:
            return _empty_gt()
        return {
            "boxes": torch.tensor(boxes, dtype=torch.float32),
            "labels": torch.tensor(labels, dtype=torch.long),
        }

# --------------------------------------------------------------------------- #
#  YOLO .txt (mỗi ảnh 1 file)
# --------------------------------------------------------------------------- #
class YoloGtLoader(BaseGtLoader):
    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        # 1) giữ nguyên cấu trúc con
        try:
            rel = image_path.relative_to(image_root)
            candidate = self.gt_root / rel.with_suffix(".txt")
            if candidate.exists():
                return candidate
        except ValueError:
            pass
        # 2) flat
        candidate = self.gt_root / (image_path.stem + ".txt")
        return candidate if candidate.exists() else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        rows: list[list[float]] = []
        for line in gt_path.read_text(encoding="utf-8").strip().splitlines():
            parts = line.split()
            if len(parts) != 5:
                continue
            rows.append(list(map(float, parts)))
        w, h = _image_size(image_path)
        return _cxcywh_norm_to_xyxy(rows, w, h)


# --------------------------------------------------------------------------- #
#  COCO JSON (một file chung)
# --------------------------------------------------------------------------- #
class CocoGtLoader(BaseGtLoader):
    def __init__(self, gt_root: Path) -> None:
        super().__init__(gt_root)
        # gt_root ở đây là đường dẫn tới file .json
        with open(gt_root, encoding="utf-8") as f:
            data = json.load(f)

        self._images_by_name: dict[str, dict] = {
            Path(im["file_name"]).name: im for im in data["images"]
        }
        self._anns_by_image: dict[int, list[dict]] = {}
        for ann in data["annotations"]:
            self._anns_by_image.setdefault(ann["image_id"], []).append(ann)
        # map category_id -> index 0..N-1 (mAP cần label dạng long bắt đầu từ 0)
        self._cat_ids = sorted({c["id"] for c in data["categories"]})
        self._cat_to_idx = {cid: i for i, cid in enumerate(self._cat_ids)}

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        return self.gt_root if image_path.name in self._images_by_name else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        info = self._images_by_name.get(image_path.name)
        if info is None:
            return _empty_gt()
        anns = self._anns_by_image.get(info["id"], [])
        if not anns:
            return _empty_gt()

        boxes, labels = [], []
        for a in anns:
            x, y, w, h = a["bbox"]  # COCO: xywh (absolute)
            boxes.append([x, y, x + w, y + h])
            labels.append(self._cat_to_idx[a["category_id"]])

        return {
            "boxes": torch.tensor(boxes, dtype=torch.float32),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


# --------------------------------------------------------------------------- #
#  VOC XML (mỗi ảnh 1 file)
# --------------------------------------------------------------------------- #
class VocGtLoader(BaseGtLoader):
    def __init__(self, gt_root: Path) -> None:
        super().__init__(gt_root)
        self._class_to_idx: dict[str, int] = {}

    def resolve(self, image_path: Path, image_root: Path) -> Optional[Path]:
        try:
            rel = image_path.relative_to(image_root)
            candidate = self.gt_root / rel.with_suffix(".xml")
            if candidate.exists():
                return candidate
        except ValueError:
            pass
        candidate = self.gt_root / (image_path.stem + ".xml")
        return candidate if candidate.exists() else None

    def load(self, gt_path: Path, image_path: Path) -> dict[str, torch.Tensor]:
        tree = ET.parse(gt_path)
        root = tree.getroot()
        boxes, labels = [], []
        for obj in root.findall("object"):
            name = obj.findtext("name", default="")
            if name not in self._class_to_idx:
                self._class_to_idx[name] = len(self._class_to_idx)
            bb = obj.find("bndbox")
            if bb is None:
                continue
            x1 = float(bb.findtext("xmin"))
            y1 = float(bb.findtext("ymin"))
            x2 = float(bb.findtext("xmax"))
            y2 = float(bb.findtext("ymax"))
            boxes.append([x1, y1, x2, y2])
            labels.append(self._class_to_idx[name])

        if not boxes:
            return _empty_gt()
        return {
            "boxes": torch.tensor(boxes, dtype=torch.float32),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


# --------------------------------------------------------------------------- #
#  Factory
# --------------------------------------------------------------------------- #
def build_gt_loader(
    gt_path: Path,
    ann_format: str,
    class_map: Optional[dict[str, int]] = None,
    geometry_filter: tuple[str, ...] = ("rectangle",),
) -> BaseGtLoader:
    if ann_format == "yolo":
        return YoloGtLoader(gt_path)
    if ann_format == "coco":
        return CocoGtLoader(gt_path)
    if ann_format == "voc":
        return VocGtLoader(gt_path)
    if ann_format in ("supervisely", "datasetninja"):
        return SuperviselyGtLoader(
            gt_path, class_map=class_map, geometry_filter=geometry_filter,
        )
    raise ValueError(f"Format GT không hỗ trợ: {ann_format}")