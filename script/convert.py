"""convert.py — Convert MỌI format → YOLO .txt + classes.txt.

Cách dùng (CLI):
    python convert.py --source ./gt --source-format supervisely \\
        --images ./images --output ./gt_yolo --categories car truck
"""

from __future__ import annotations

import argparse
import json
from os.path import normcase
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Optional

import cv2

try:
    from PIL import Image as _PILImage  # Pillow có sẵn qua ultralytics
    _HAS_PIL = True
except ImportError:
    _PILImage = None
    _HAS_PIL = False

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def _read_image_size(path: Path) -> tuple[int, int]:
    """Ưu tiên đọc header (PIL); fallback cv2.imread."""
    if _HAS_PIL:
        try:
            with _PILImage.open(path) as im:
                return im.size
        except Exception:
            pass
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"Không đọc được ảnh: {path}")
    h, w = img.shape[:2]
    return w, h


def _bbox_from_points(pts: list[list[float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))


# ---------- LOADERS → COCO dict ----------
def _empty(): return {"images": [], "annotations": [], "categories": []}
def _cats(names): return [{"id": i + 1, "name": n} for i, n in enumerate(names)]


def load_supervisely(gt_dir, images_dir, geometry_filter, categories):
    coco = _empty()
    jsons = sorted(gt_dir.rglob("*.json"))
    if categories is None:
        found = set()
        for jf in jsons:
            try: d = json.loads(jf.read_text(encoding="utf-8"))
            except Exception: continue
            for o in d.get("objects", []):
                if o.get("geometryType") in geometry_filter:
                    found.add(o.get("classTitle", ""))
        categories = sorted(found)
    c2i = {n: i + 1 for i, n in enumerate(categories)}
    coco["categories"] = _cats(categories)
    skipped = defaultdict(int)
    next_img = next_ann = 1
    for jf in jsons:
        try: d = json.loads(jf.read_text(encoding="utf-8"))
        except Exception: skipped["bad_json"] += 1; continue
        rel = jf.relative_to(gt_dir)
        if rel.name.endswith((".jpg.json", ".png.json", ".jpeg.json", ".bmp.json")):
            image_rel = rel.with_suffix("")
        else:
            image_rel = rel.with_suffix(".jpg")
        ip = images_dir / image_rel
        if not ip.exists():
            cands = list(images_dir.rglob(image_rel.name))
            if not cands: skipped["missing_image"] += 1; continue
            ip = cands[0]; image_rel = ip.relative_to(images_dir)
        sz = d.get("size") or {}
        w, h = int(sz.get("width", 0)), int(sz.get("height", 0))
        if w <= 0 or h <= 0: w, h = _read_image_size(ip)
        iid = next_img; next_img += 1
        coco["images"].append({"id": iid, "file_name": image_rel.as_posix(),
                               "width": w, "height": h})
        for o in d.get("objects", []):
            if o.get("geometryType") not in geometry_filter:
                skipped["filtered_geometry"] += 1; continue
            title = o.get("classTitle", "")
            if title not in c2i: skipped["unknown_class"] += 1; continue
            ext = o.get("points", {}).get("exterior", [])
            if not ext: skipped["degenerate"] += 1; continue
            x1, y1, x2, y2 = _bbox_from_points(ext)
            bw, bh = x2 - x1, y2 - y1
            if bw <= 0 or bh <= 0: skipped["degenerate"] += 1; continue
            coco["annotations"].append({
                "id": next_ann, "image_id": iid, "category_id": c2i[title],
                "bbox": [x1, y1, bw, bh],
            }); next_ann += 1
    return coco, dict(skipped)


def load_coco(json_path: Path):
    d = json.loads(json_path.read_text(encoding="utf-8"))
    for k in ("images", "annotations", "categories"):
        if k not in d: raise ValueError(f"COCO thiếu key '{k}': {json_path}")
    return d, {}


def load_yolo(gt_dir, images_dir, classes_file, categories):
    coco = _empty()
    if categories is None and classes_file and classes_file.exists():
        categories = [l.strip() for l in
                      classes_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if categories is None:
        max_id = -1
        for t in gt_dir.rglob("*.txt"):
            for line in t.read_text(encoding="utf-8").splitlines():
                p = line.split()
                if p:
                    try: max_id = max(max_id, int(p[0]))
                    except ValueError: pass
        categories = [f"class_{i}" for i in range(max_id + 1)]
    c2i = {n: i + 1 for i, n in enumerate(categories)}
    coco["categories"] = _cats(categories)
    next_img = next_ann = 1
    skipped = defaultdict(int)
    labels_by_name = None
    for ip in sorted(p for p in images_dir.rglob("*") if p.suffix.lower() in IMG_EXTS):
        try: rel = ip.relative_to(images_dir)
        except ValueError: rel = Path(ip.name)
        lp = (gt_dir / rel).with_suffix(".txt")
        if not lp.exists(): lp = gt_dir / (ip.stem + ".txt")
        if not lp.exists():
            if labels_by_name is None:
                labels_by_name = defaultdict(list)
                for label in gt_dir.rglob("*.txt"):
                    labels_by_name[normcase(label.name)].append(label)
            matches = labels_by_name[normcase(ip.with_suffix(".txt").name)]
            if len(matches) == 1: lp = matches[0]
        try: w, h = _read_image_size(ip)
        except ValueError:
            skipped["missing_image"] += 1; continue
        iid = next_img; next_img += 1
        coco["images"].append({"id": iid, "file_name": rel.as_posix(),
                               "width": w, "height": h})
        if not lp.exists(): continue
        for line in lp.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) != 5: skipped["degenerate"] += 1; continue
            try:
                cid = int(parts[0]); cx, cy, bw, bh = map(float, parts[1:])
            except ValueError: skipped["degenerate"] += 1; continue
            if cid < 0 or cid >= len(categories):
                skipped["unknown_class"] += 1; continue
            x = (cx - bw / 2) * w; y = (cy - bh / 2) * h
            W = bw * w; H = bh * h
            if W <= 0 or H <= 0: skipped["degenerate"] += 1; continue
            coco["annotations"].append({
                "id": next_ann, "image_id": iid,
                "category_id": c2i[categories[cid]], "bbox": [x, y, W, H],
            }); next_ann += 1
    return coco, dict(skipped)


def _image_relative_path(name: str) -> Path:
    rel = Path(name.replace("\\", "/"))
    if not rel.name or rel.anchor or ".." in rel.parts or ":" in name:
        raise ValueError("Tên ảnh GT phải là đường dẫn tương đối trong bộ ảnh.")
    return rel


def load_voc(gt_dir, images_dir, categories=None):
    coco = _empty()
    xmls = sorted(gt_dir.rglob("*.xml"))
    if categories is None:
        s = set()
        for x in xmls:
            try: root = ET.parse(x).getroot()
            except Exception: continue
            for o in root.findall("object"):
                n = o.findtext("name", default="").strip()
                if n: s.add(n)
        categories = sorted(s)
    c2i = {n: i + 1 for i, n in enumerate(categories)}
    coco["categories"] = _cats(categories)
    next_img = next_ann = 1
    skipped = defaultdict(int)
    for x in xmls:
        try: root = ET.parse(x).getroot()
        except Exception: skipped["bad_xml"] += 1; continue
        fname = _image_relative_path(root.findtext("filename", default=x.stem + ".jpg")).as_posix()
        sz = root.find("size")
        if sz is not None:
            w = int(sz.findtext("width", default="0"))
            h = int(sz.findtext("height", default="0"))
        else: w = h = 0
        if w <= 0 or h <= 0:
            ip = images_dir / fname
            if not ip.exists():
                cands = list(images_dir.rglob(fname))
                if not cands: skipped["missing_image"] += 1; continue
                ip = cands[0]
            try: w, h = _read_image_size(ip)
            except ValueError:
                skipped["missing_image"] += 1; continue
        iid = next_img; next_img += 1
        coco["images"].append({"id": iid, "file_name": fname,
                               "width": w, "height": h})
        for o in root.findall("object"):
            name = o.findtext("name", default="").strip()
            if name not in c2i: skipped["unknown_class"] += 1; continue
            bb = o.find("bndbox")
            if bb is None: skipped["degenerate"] += 1; continue
            x1 = float(bb.findtext("xmin")); y1 = float(bb.findtext("ymin"))
            x2 = float(bb.findtext("xmax")); y2 = float(bb.findtext("ymax"))
            bw, bh = x2 - x1, y2 - y1
            if bw <= 0 or bh <= 0: skipped["degenerate"] += 1; continue
            coco["annotations"].append({
                "id": next_ann, "image_id": iid,
                "category_id": c2i[name], "bbox": [x1, y1, bw, bh],
            }); next_ann += 1
    return coco, dict(skipped)


# ---------- SAVER (chỉ YOLO) ----------
def save_yolo(coco: dict, output_dir: Path) -> list[str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    cats = sorted(coco["categories"], key=lambda c: c["id"])
    c2i = {c["id"]: i for i, c in enumerate(cats)}
    names = [c["name"] for c in cats]
    anns_by_img = defaultdict(list)
    for a in coco["annotations"]:
        anns_by_img[a["image_id"]].append(a)
    for img in coco["images"]:
        rel = _image_relative_path(img["file_name"])
        out = (output_dir / rel).with_suffix(".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        W, H = img["width"], img["height"]
        lines = []
        for a in anns_by_img.get(img["id"], []):
            x, y, bw, bh = a["bbox"]
            cx = (x + bw / 2) / W; cy = (y + bh / 2) / H
            nw = bw / W; nh = bh / H
            lines.append(f"{c2i[a['category_id']]} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
        out.write_text("\n".join(lines), encoding="utf-8")
    (output_dir / "classes.txt").write_text("\n".join(names), encoding="utf-8")
    return names


# ---------- Public API ----------
def convert_to_yolo(gt_path: Path, ann_format: str, images_dir: Path,
                    output_dir: Path, categories: Optional[list[str]] = None,
                    geometry_filter: tuple[str, ...] = ("rectangle",),
                    classes_file: Optional[Path] = None) -> dict:
    """Convert bất kỳ format → YOLO .txt. Trả dict thống kê."""
    if ann_format in ("supervisely", "datasetninja"):
        coco, skipped = load_supervisely(gt_path, images_dir,
                                         geometry_filter, categories)
    elif ann_format == "coco":
        coco, skipped = load_coco(gt_path)
    elif ann_format == "yolo":
        coco, skipped = load_yolo(gt_path, images_dir, classes_file, categories)
    elif ann_format == "voc":
        coco, skipped = load_voc(gt_path, images_dir, categories)
    else:
        raise ValueError(f"Format không hỗ trợ: {ann_format}")
    save_yolo(coco, output_dir)
    return {
        "kept": len(coco["annotations"]),
        "filtered_geometry": skipped.get("filtered_geometry", 0),
        "degenerate": skipped.get("degenerate", 0),
        "unknown_class": skipped.get("unknown_class", 0),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Convert mọi format → YOLO .txt")
    p.add_argument("--source", required=True, type=Path)
    p.add_argument("--source-format", required=True,
                   choices=["supervisely", "datasetninja", "coco", "yolo", "voc"])
    p.add_argument("--images", type=Path, default=None,
                   help="Folder ảnh (bắt buộc trừ COCO)")
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--categories", nargs="+", default=None)
    p.add_argument("--gt-geometry", nargs="+",
                   choices=["rectangle", "polygon", "line"],
                   default=["rectangle"])
    p.add_argument("--classes-file", type=Path, default=None)
    args = p.parse_args()
    if args.source_format != "coco" and args.images is None:
        print("[ERROR] --images bắt buộc", file=sys.stderr); return 1
    stats = convert_to_yolo(
        args.source, args.source_format, args.images, args.output,
        categories=args.categories,
        geometry_filter=tuple(args.gt_geometry),
        classes_file=args.classes_file,
    )
    print(f"[OK] {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
