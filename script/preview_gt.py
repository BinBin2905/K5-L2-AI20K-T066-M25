#!/usr/bin/env python3
"""Preview GT (YOLO) hoặc side-by-side GT | Prelabel."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from utils import (
    IMG_EXTS, color_for, collect_yolo_side, draw_box,
    read_classes_txt, safe_imread, safe_imwrite,
)


def _draw(image, boxes, color_cache, header_label=None) -> np.ndarray:
    vis = image.copy()
    counts = defaultdict(int)
    for name, _ in boxes: counts[name] += 1
    for name, (x1, y1, x2, y2) in boxes:
        c = color_for(name, color_cache)
        draw_box(vis, x1, y1, x2, y2, c, name)
    if header_label is not None:
        parts = [f"{k}: {v}" for k, v in sorted(counts.items())]
        text = f"{header_label} [{len(boxes)} boxes]" + (
            "  " + " | ".join(parts) if parts else "")
        cv2.rectangle(vis, (0, 0), (vis.shape[1], 28), (0, 0, 0), -1)
        cv2.putText(vis, text, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 255, 0), 1, cv2.LINE_AA)
    return vis


def _sbs(image, gt, pre, cache) -> np.ndarray:
    L = _draw(image, gt, cache, "GT")
    R = _draw(image, pre, cache, "Prelabel")
    sep = np.full((L.shape[0], 4, 3), 255, dtype=np.uint8)
    return np.hstack([L, sep, R])


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--gt", required=True, type=Path, help="Folder YOLO .txt GT")
    p.add_argument("--images", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--no-header", action="store_true")
    p.add_argument("--preview-with-prelabel", action="store_true")
    p.add_argument("--prelabel", type=Path, default=None)
    p.add_argument("--class-names", type=Path, default=None)
    args = p.parse_args()

    if not args.gt.is_dir() or not args.images.is_dir():
        print("[ERROR] --gt và --images phải là folder", file=sys.stderr)
        return 1
    if args.preview_with_prelabel:
        if args.prelabel is None or not args.prelabel.is_dir():
            print("[ERROR] --prelabel bắt buộc và là folder", file=sys.stderr)
            return 1

    args.output.mkdir(parents=True, exist_ok=True)
    gt_names = read_classes_txt(args.gt / "classes.txt")
    if not gt_names:
        print("[WARNING] Không có classes.txt — GT hiện cls_<id>", file=sys.stderr)

    model_names: list[str] = []
    if args.class_names and args.class_names.exists():
        raw = json.loads(args.class_names.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            max_id = max(int(k) for k in raw) if raw else -1
            model_names = ["cls_0"] * (max_id + 1)
            for k, v in raw.items():
                model_names[int(k)] = str(v)
        elif isinstance(raw, list):
            model_names = [str(x) for x in raw]

    images = sorted(x for x in args.images.rglob("*")
                    if x.suffix.lower() in IMG_EXTS)
    total = len(images)
    print(f"[INFO] {total} ảnh")

    cache: dict[str, tuple[int, int, int]] = {}
    ok = missing_gt = missing_pre = failed = 0
    errors = []
    for i, ip in enumerate(images, start=1):
        try:
            img = safe_imread(ip)
            if img is None:
                raise ValueError(f"Không đọc được: {ip}")
            gt = collect_yolo_side(ip, args.images, args.gt, gt_names)
            if not gt and not (args.gt / (ip.stem + ".txt")).exists():
                missing_gt += 1
                print(f"[WARNING] Thiếu GT: {ip.name}")
                continue
            if args.preview_with_prelabel:
                pre = collect_yolo_side(ip, args.images, args.prelabel, model_names)
                if not pre and not (args.prelabel / (ip.stem + ".txt")).exists():
                    missing_pre += 1
                vis = _sbs(img, gt, pre, cache)
                out = args.output / f"{ip.stem}_compare{ip.suffix}"
            else:
                vis = _draw(img, gt, cache,
                            None if args.no_header else "")
                out = args.output / ip.name
            safe_imwrite(out, vis)
            ok += 1
            if i % max(1, total // 20) == 0 or i == total:
                print(f"[PROGRESS] {i}/{total} ok={ok} miss_gt={missing_gt} "
                      f"miss_pre={missing_pre} fail={failed}")
        except Exception as e:
            failed += 1
            errors.append({"file": str(ip), "error": repr(e)})
            print(f"[ERROR] {ip.name} — {e!r}")

    print(f"\n[OK] ok={ok} miss_gt={missing_gt} "
          f"miss_pre={missing_pre} fail={failed}")
    if errors:
        (args.output / "_errors.json").write_text(
            json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())