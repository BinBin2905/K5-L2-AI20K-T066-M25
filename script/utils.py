"""Tiện ích: logging, I/O Unicode, ZIP an toàn, JSON sanitize, vẽ box."""

from __future__ import annotations

import json
import logging
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


class Logger:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._logger = logging.Logger("prelabel")
        self._logger.setLevel(logging.DEBUG)
        fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                datefmt="%Y-%m-%d %H:%M:%S")
        ch = logging.StreamHandler(sys.stdout); ch.setFormatter(fmt)
        fh = logging.FileHandler(self.log_path, encoding="utf-8"); fh.setFormatter(fmt)
        self._logger.addHandler(ch); self._logger.addHandler(fh)

    def close(self) -> None:
        for handler in self._logger.handlers[:]:
            self._logger.removeHandler(handler)
            handler.close()

    def info(self, m: str) -> None: self._logger.info(f"[INFO] {m}")
    def ok(self, m: str) -> None: self._logger.info(f"[OK] {m}")
    def warning(self, m: str) -> None: self._logger.warning(f"[WARNING] {m}")
    def error(self, m: str) -> None: self._logger.error(f"[ERROR] {m}")
    def progress(self, m: str) -> None: self._logger.info(f"[PROGRESS] {m}")


def safe_extract_zip(zip_path: Path, extract_to: Path) -> Path:
    """Giải nén ZIP có chống zip-slip (validate từng entry)."""
    extract_to.mkdir(parents=True, exist_ok=True)
    extract_to_resolved = extract_to.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (extract_to / member.filename).resolve()
            if extract_to_resolved not in target.parents and target != extract_to_resolved:
                raise ValueError(f"ZIP có entry không an toàn (zip-slip): {member.filename}")
            zf.extract(member, extract_to)
    return extract_to


def resolve_input(input_path: Path, temp_dir: Path) -> Path:
    if input_path.suffix.lower() == ".zip":
        return safe_extract_zip(input_path, temp_dir / "extracted")
    if input_path.is_dir():
        return input_path
    raise ValueError(f"Input không hợp lệ: {input_path} (phải là folder hoặc .zip)")


def find_images(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in IMG_EXTS)


def _sanitize(obj: Any) -> Any:
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    return obj


def write_json(path: Path, data: Any) -> None:
    """Ghi JSON; NaN/Inf → null. allow_nan=False để đảm bảo file luôn hợp lệ."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(_sanitize(data), f, ensure_ascii=False, indent=2, allow_nan=False)


# ---------- I/O ảnh Unicode Windows ----------
def safe_imread(path: Path) -> Optional[np.ndarray]:
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except OSError:
        return None


def safe_imwrite(path: Path, img: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower() or ".jpg"
    ok, buf = cv2.imencode(ext, img)
    if not ok:
        raise IOError(f"cv2.imencode thất bại: {path}")
    buf.tofile(str(path))


# ---------- Màu + vẽ box ----------
_PALETTE = [
    (0, 255, 0), (0, 128, 255), (255, 0, 0), (0, 0, 255), (255, 0, 255),
    (0, 255, 255), (128, 0, 255), (255, 128, 0), (128, 255, 0), (0, 255, 128),
    (200, 200, 0), (200, 0, 200), (0, 128, 128), (128, 128, 0), (128, 0, 128),
]


def color_for(name: str, cache: dict[str, tuple[int, int, int]]) -> tuple[int, int, int]:
    if name not in cache:
        cache[name] = _PALETTE[len(cache) % len(_PALETTE)]
    return cache[name]


def draw_box(img: np.ndarray, x1: float, y1: float, x2: float, y2: float,
             color: tuple[int, int, int], label: str,
             font_scale: float = 0.5, thickness: int = 2) -> None:
    p1, p2 = (int(x1), int(y1)), (int(x2), int(y2))
    cv2.rectangle(img, p1, p2, color, thickness)
    (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX,
                                         font_scale, 1)
    yt = max(p1[1] - 4, th + 4)
    cv2.rectangle(img, (p1[0], yt - th - baseline),
                  (p1[0] + tw + 4, yt + baseline), color, -1)
    cv2.putText(img, label, (p1[0] + 2, yt - 2),
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255),
                1, cv2.LINE_AA)


# ---------- YOLO .txt ----------
def parse_yolo_txt(path: Path) -> list[tuple[int, float, float, float, float]]:
    """Trả về list (class_id, cx, cy, w, h) — bỏ qua dòng lỗi."""
    out: list[tuple[int, float, float, float, float]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.strip().splitlines():
        parts = line.split()
        if len(parts) != 5:
            continue
        try:
            cid = int(parts[0])
            cx, cy, w, h = map(float, parts[1:])
        except ValueError:
            continue
        out.append((cid, cx, cy, w, h))
    return out


def read_classes_txt(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def find_gt_yolo(image_path: Path, images_root: Path, gt_yolo_dir: Path) -> Optional[Path]:
    try:
        rel = image_path.relative_to(images_root)
        p = (gt_yolo_dir / rel).with_suffix(".txt")
        if p.exists():
            return p
    except ValueError:
        pass
    p = gt_yolo_dir / (image_path.stem + ".txt")
    return p if p.exists() else None


def find_prelabel(image_path: Path, images_root: Path, prelabel_root: Path) -> Optional[Path]:
    return find_gt_yolo(image_path, images_root, prelabel_root)


def collect_yolo_side(image_path: Path, images_root: Path, yolo_dir: Path,
                      class_names: list[str]
                      ) -> list[tuple[str, list[float]]]:
    """Đọc 1 file YOLO .txt → list (name, [x1,y1,x2,y2]) theo pixel."""
    gt_path = find_gt_yolo(image_path, images_root, yolo_dir)
    if gt_path is None:
        return []
    img = safe_imread(image_path)
    if img is None:
        return []
    H, W = img.shape[:2]
    out = []
    for cid, cx, cy, w, h in parse_yolo_txt(gt_path):
        name = class_names[cid] if 0 <= cid < len(class_names) else f"cls_{cid}"
        out.append((name, [
            (cx - w / 2) * W, (cy - h / 2) * H,
            (cx + w / 2) * W, (cy + h / 2) * H,
        ]))
    return out