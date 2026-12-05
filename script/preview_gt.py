#!/usr/bin/env python3
"""Tạo preview từ folder GT Supervisely/DatasetNinja.

Modes:
  1. GT preview (mặc định): vẽ bbox GT lên ảnh.
  2. Side-by-side (--preview-with-prelabel): so sánh GT vs prelabel trên cùng ảnh.
     - Trái  = GT (đọc từ --gt folder, Supervisely format)
     - Phải  = Prelabel (đọc từ --prelabel folder, YOLO .txt format)

Cách dùng:
    # Mode 1: chỉ vẽ GT
    python preview_gt.py --gt ./gt --images ./images --output ./preview_gt

    # Mode 2: so sánh GT vs prelabel
    python preview_gt.py --gt ./gt --images ./images --output ./preview_cmp \\
        --preview-with-prelabel --prelabel ./prelabel/yolo26m_prelabel \\
        --class-names ./class_names.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

import cv2
import numpy as np


# Bảng màu cố định theo tên class (BGR)
_PALETTE = [
    (0, 255, 0), (0, 128, 255), (255, 0, 0), (0, 0, 255), (255, 0, 255),
    (0, 255, 255), (128, 0, 255), (255, 128, 0), (128, 255, 0), (0, 255, 128),
    (200, 200, 0), (200, 0, 200), (0, 128, 128), (128, 128, 0), (128, 0, 128),
]

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


# --------------------------------------------------------------------------- #
#  I/O helpers (an toàn Unicode trên Windows)
# --------------------------------------------------------------------------- #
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
        raise IOError(f"imencode thất bại: {path}")
    buf.tofile(str(path))


# --------------------------------------------------------------------------- #
#  Color
# --------------------------------------------------------------------------- #
def color_for(
    class_name: str, cache: dict[str, tuple[int, int, int]]
) -> tuple[int, int, int]:
    if class_name not in cache:
        cache[class_name] = _PALETTE[len(cache) % len(_PALETTE)]
    return cache[class_name]


# --------------------------------------------------------------------------- #
#  Resolvers
# --------------------------------------------------------------------------- #
def find_gt_for_image(
    image_path: Path, gt_root: Path, images_root: Path
) -> Optional[Path]:
    """Tìm file GT Supervisely tương ứng ảnh."""
    # 1) Nested: giữ cấu trúc con
    try:
        rel = image_path.relative_to(images_root)
        for name in (rel.name + ".json", rel.stem + ".json"):
            c = gt_root / rel.parent / name
            if c.exists():
                return c
    except ValueError:
        pass
    # 2) Flat
    for name in (image_path.name + ".json", image_path.stem + ".json"):
        c = gt_root / name
        if c.exists():
            return c
    return None


def find_prelabel_for_image(
    image_path: Path, prelabel_root: Path, images_root: Path
) -> Optional[Path]:
    """Tìm file .txt prelabel tương ứng ảnh."""
    # 1) Nested
    try:
        rel = image_path.relative_to(images_root)
        c = (prelabel_root / rel).with_suffix(".txt")
        if c.exists():
            return c
    except ValueError:
        pass
    # 2) Flat
    c = prelabel_root / (image_path.stem + ".txt")
    if c.exists():
        return c
    return None


# --------------------------------------------------------------------------- #
#  Loaders
# --------------------------------------------------------------------------- #
def load_gt_rectangles(gt_path: Path) -> list[tuple[str, list[float]]]:
    """Đọc GT Supervisely, trả về list (classTitle, [x1, y1, x2, y2])."""
    data = json.loads(gt_path.read_text(encoding="utf-8"))
    result: list[tuple[str, list[float]]] = []

    for obj in data.get("objects", []):
        if obj.get("geometryType") != "rectangle":
            continue
        title = obj.get("classTitle", "unknown")
        exterior = obj.get("points", {}).get("exterior", [])
        if len(exterior) < 2:
            continue
        xs = [p[0] for p in exterior]
        ys = [p[1] for p in exterior]
        x1, y1, x2, y2 = float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))
        if x2 <= x1 or y2 <= y1:
            continue
        result.append((title, [x1, y1, x2, y2]))
    return result


def load_yolo_prelabels(
    txt_path: Path,
    img_w: int,
    img_h: int,
    class_names: dict[int, str],
) -> list[tuple[str, list[float]]]:
    """Đọc YOLO .txt prelabel, trả về list (class_name, [x1, y1, x2, y2])."""
    result: list[tuple[str, list[float]]] = []
    try:
        content = txt_path.read_text(encoding="utf-8")
    except OSError:
        return result

    for line in content.strip().splitlines():
        parts = line.split()
        if len(parts) != 5:
            continue
        try:
            cls_id = int(parts[0])
            cx, cy, w, h = map(float, parts[1:])
        except ValueError:
            continue
        x1 = (cx - w / 2) * img_w
        y1 = (cy - h / 2) * img_h
        x2 = (cx + w / 2) * img_w
        y2 = (cy + h / 2) * img_h
        if x2 <= x1 or y2 <= y1:
            continue
        name = class_names.get(cls_id, f"cls_{cls_id}")
        result.append((name, [x1, y1, x2, y2]))
    return result


def load_class_names(path: Optional[Path]) -> dict[int, str]:
    """Đọc JSON {id: name} hoặc {"id": name}. Trả {} nếu không có."""
    if path is None or not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {int(k): str(v) for k, v in data.items()}


# --------------------------------------------------------------------------- #
#  Drawing
# --------------------------------------------------------------------------- #
def _draw_one_side(
    image: np.ndarray,
    boxes: list[tuple[str, list[float]]],
    color_cache: dict[str, tuple[int, int, int]],
    draw_header: bool,
    header_label: Optional[str] = None,
) -> np.ndarray:
    """Vẽ box + label + header (nếu bật)."""
    vis = image.copy()
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    thickness = 2
    text_thickness = 1

    counts: dict[str, int] = defaultdict(int)
    for title, _ in boxes:
        counts[title] += 1

    for title, (x1, y1, x2, y2) in boxes:
        color = color_for(title, color_cache)
        p1, p2 = (int(x1), int(y1)), (int(x2), int(y2))
        cv2.rectangle(vis, p1, p2, color, thickness)

        (tw, th), baseline = cv2.getTextSize(
            title, font, font_scale, text_thickness
        )
        y_text = max(p1[1] - 4, th + 4)
        cv2.rectangle(
            vis,
            (p1[0], y_text - th - baseline),
            (p1[0] + tw + 4, y_text + baseline),
            color, -1,
        )
        cv2.putText(
            vis, title, (p1[0] + 2, y_text - 2),
            font, font_scale, (255, 255, 255), text_thickness, cv2.LINE_AA,
        )

    if draw_header:
        parts = [f"{k}: {v}" for k, v in sorted(counts.items())]
        header = f"[{len(boxes)} boxes]" + ("  " + " | ".join(parts) if parts else "")
        if header_label:
            header = f"{header_label}  {header}"
        cv2.rectangle(vis, (0, 0), (vis.shape[1], 28), (0, 0, 0), -1)
        cv2.putText(vis, header, (8, 20), font, 0.55, (0, 255, 0), 1, cv2.LINE_AA)

    return vis


def draw_gt_only(
    image: np.ndarray,
    boxes: list[tuple[str, list[float]]],
    color_cache: dict[str, tuple[int, int, int]],
    draw_header: bool,
) -> np.ndarray:
    """Chế độ 1: chỉ vẽ GT."""
    return _draw_one_side(image, boxes, color_cache, draw_header)


def draw_side_by_side(
    image: np.ndarray,
    gt_boxes: list[tuple[str, list[float]]],
    prelabel_boxes: list[tuple[str, list[float]]],
    color_cache: dict[str, tuple[int, int, int]],
    draw_header: bool,
) -> np.ndarray:
    """Chế độ 2: trái = GT, phải = Prelabel, có separator trắng."""
    left = _draw_one_side(
        image, gt_boxes, color_cache, draw_header, header_label="GT",
    )
    right = _draw_one_side(
        image, prelabel_boxes, color_cache, draw_header, header_label="Prelabel",
    )

    h = max(left.shape[0], right.shape[0])
    # Pad nếu chiều cao lệch (thường không xảy ra vì cùng ảnh gốc)
    if left.shape[0] < h:
        left = cv2.copyMakeBorder(
            left, 0, h - left.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0)
        )
    if right.shape[0] < h:
        right = cv2.copyMakeBorder(
            right, 0, h - right.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0)
        )

    sep = np.full((h, 4, 3), (255, 255, 255), dtype=np.uint8)
    return np.hstack([left, sep, right])


# --------------------------------------------------------------------------- #
#  Main
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview GT (Supervisely) hoặc so sánh side-by-side với prelabel."
    )
    parser.add_argument("--gt", required=True, type=Path,
                        help="Folder chứa file .json GT (Supervisely)")
    parser.add_argument("--images", required=True, type=Path,
                        help="Folder chứa ảnh gốc")
    parser.add_argument("--output", required=True, type=Path,
                        help="Folder xuất preview")
    parser.add_argument("--no-header", action="store_true",
                        help="Không vẽ header tổng quan ở đầu ảnh")

    # --- Prelabel side-by-side ---
    parser.add_argument("--preview-with-prelabel", action="store_true",
                        help="Bật chế độ side-by-side: trái=GT, phải=Prelabel. "
                             "Yêu cầu thêm --prelabel.")
    parser.add_argument("--prelabel", type=Path, default=None,
                        help="Folder chứa file .txt prelabel (YOLO format). "
                             "Thường là <output>/<model>_prelabel/")
    parser.add_argument("--class-names", type=Path, default=None,
                        help="File JSON {class_id: name} để hiện tên class "
                             "trong prelabel. Nếu không có → hiện cls_<id>.")

    args = parser.parse_args()

    # --- Validate ---
    if not args.gt.is_dir():
        print(f"[ERROR] --gt không phải folder: {args.gt}", file=sys.stderr)
        return 1
    if not args.images.is_dir():
        print(f"[ERROR] --images không phải folder: {args.images}", file=sys.stderr)
        return 1

    if args.preview_with_prelabel:
        if args.prelabel is None:
            print("[ERROR] --preview-with-prelabel yêu cầu --prelabel <folder>",
                  file=sys.stderr)
            return 1
        if not args.prelabel.is_dir():
            print(f"[ERROR] --prelabel không phải folder: {args.prelabel}",
                  file=sys.stderr)
            return 1
    elif args.prelabel is not None:
        print("[WARNING] --prelabel được truyền nhưng thiếu --preview-with-prelabel. "
              "Bỏ qua --prelabel.", file=sys.stderr)

    args.output.mkdir(parents=True, exist_ok=True)

    class_names = load_class_names(args.class_names)
    if args.preview_with_prelabel and not class_names:
        print("[WARNING] Không có --class-names → prelabel sẽ hiện 'cls_<id>'. "
              "Tạo file JSON map id→name nếu muốn hiện tên.", file=sys.stderr)

    # --- Liệt kê ảnh ---
    images = sorted(p for p in args.images.rglob("*") if p.suffix.lower() in IMG_EXTS)
    total = len(images)
    print(f"[INFO] Tìm thấy {total} ảnh trong {args.images}")
    print(f"[INFO] Output: {args.output}")
    if args.preview_with_prelabel:
        print(f"[INFO] Mode: SIDE-BY-SIDE (GT | Prelabel)")
        print(f"[INFO] Prelabel folder: {args.prelabel}")
    else:
        print(f"[INFO] Mode: GT only")

    color_cache: dict[str, tuple[int, int, int]] = {}
    ok, missing_gt, missing_prelabel, failed = 0, 0, 0, 0
    errors: list[dict] = []

    for i, img_path in enumerate(images, start=1):
        try:
            # Đọc ảnh
            img = safe_imread(img_path)
            if img is None:
                raise ValueError(f"Không đọc được ảnh: {img_path}")
            h, w = img.shape[:2]

            # GT
            gt_path = find_gt_for_image(img_path, args.gt, args.images)
            if gt_path is None:
                missing_gt += 1
                print(f"[WARNING] Không tìm thấy GT cho {img_path.name}")
                continue
            gt_boxes = load_gt_rectangles(gt_path)

            # Render
            if args.preview_with_prelabel:
                pre_path = find_prelabel_for_image(
                    img_path, args.prelabel, args.images
                )
                if pre_path is None:
                    missing_prelabel += 1
                    print(f"[WARNING] Không tìm thấy prelabel cho {img_path.name} "
                          f"→ vẽ prelabel rỗng")
                    pre_boxes: list[tuple[str, list[float]]] = []
                else:
                    pre_boxes = load_yolo_prelabels(
                        pre_path, w, h, class_names
                    )

                vis = draw_side_by_side(
                    img, gt_boxes, pre_boxes, color_cache,
                    draw_header=not args.no_header,
                )
                out_name = img_path.stem + "_compare" + img_path.suffix
            else:
                vis = draw_gt_only(
                    img, gt_boxes, color_cache,
                    draw_header=not args.no_header,
                )
                out_name = img_path.name

            out_path = args.output / out_name
            safe_imwrite(out_path, vis)
            ok += 1

            if i % max(1, total // 20) == 0 or i == total:
                print(f"[PROGRESS] {i}/{total} — ok={ok}, "
                      f"missing_gt={missing_gt}, missing_prelabel={missing_prelabel}, "
                      f"failed={failed}")

        except Exception as exc:
            failed += 1
            errors.append({"file": str(img_path), "error": repr(exc)})
            print(f"[ERROR] {img_path.name} — {exc!r}")
            continue

    # --- Summary ---
    print("\n=== KẾT QUẢ ===")
    print(f"Tổng ảnh        : {total}")
    print(f"Thành công      : {ok}")
    print(f"Thiếu GT        : {missing_gt}")
    if args.preview_with_prelabel:
        print(f"Thiếu prelabel  : {missing_prelabel}")
    print(f"Lỗi             : {failed}")
    print(f"Output folder   : {args.output}")

    if errors:
        err_path = args.output / "_errors.json"
        err_path.write_text(
            json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[INFO] Chi tiết lỗi: {err_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())