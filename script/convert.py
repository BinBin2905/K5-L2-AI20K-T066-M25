#!/usr/bin/env python3
"""convert.py — Chuyển đổi giữa các format annotation.

Format chuẩn: COCO JSON.

Internal representation là COCO-style dict:
    {
        "images": [{"id": int, "file_name": str, "width": int, "height": int}, ...],
        "annotations": [{"id": int, "image_id": int, "category_id": int,
                         "bbox": [x, y, w, h], "area": float, "iscrowd": int,
                         "segmentation": [[x1,y1,x2,y2,...]] | None}, ...],
        "categories": [{"id": int, "name": str}, ...],
    }

Mọi loader đọc → COCO dict. Mọi saver ghi từ COCO dict.
→ Nguồn nào cũng convert được sang đích nào (N×N).

Cách dùng:
    python convert.py --source ./gt --source-format supervisely \\
        --images ./images --output ./converted --output-format coco
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Optional

import cv2
import numpy as np


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def _read_image_size(path: Path) -> tuple[int, int]:
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"Không đọc được ảnh: {path}")
    h, w = img.shape[:2]
    return w, h


def _polygon_area(points: list[float]) -> float:
    """Shoelace — points = [x1, y1, x2, y2, ...]."""
    if len(points) < 6:
        return 0.0
    pts = np.array(points).reshape(-1, 2)
    x, y = pts[:, 0], pts[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))))


def _bbox_from_points(points: list[list[float]]) -> tuple[float, float, float, float]:
    """(x1, y1, x2, y2) từ list điểm."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))


def _make_categories(names: list[str]) -> list[dict]:
    """Category list từ tên (1-indexed, giữ thứ tự)."""
    return [{"id": i + 1, "name": n} for i, n in enumerate(names)]


def _empty_coco() -> dict:
    return {"images": [], "annotations": [], "categories": []}


# --------------------------------------------------------------------------- #
#  LOADERS → COCO dict
# --------------------------------------------------------------------------- #
def load_supervisely(
    gt_dir: Path,
    images_dir: Path,
    geometry_filter: tuple[str, ...] = ("rectangle",),
    categories: Optional[list[str]] = None,
) -> dict:
    """Đọc Supervisely/DatasetNinja folder → COCO, giữ subdir."""
    coco = _empty_coco()
    json_files = sorted(gt_dir.rglob("*.json"))

    if categories is None:
        found = set()
        for jf in json_files:
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue
            for obj in data.get("objects", []):
                if obj.get("geometryType") in geometry_filter:
                    found.add(obj.get("classTitle", ""))
        categories = sorted(found)
    cat_to_id = {name: i + 1 for i, name in enumerate(categories)}
    coco["categories"] = _make_categories(categories)

    skipped = defaultdict(int)
    next_img_id = 1
    next_ann_id = 1

    for jf in json_files:
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            skipped["bad_json"] += 1
            continue

        # Tên ảnh tương đối so với gt_dir — GIỮ SUBDIR
        rel_json = jf.relative_to(gt_dir)  # "a/foo.jpg.json"
        if rel_json.name.endswith((".jpg.json", ".png.json",
                                     ".jpeg.json", ".bmp.json")):
            # strip ".json" → giữ đuôi ảnh
            image_rel = rel_json.with_suffix("")  # "a/foo.jpg"
        else:
            # fallback: "a/foo.json" → "a/foo.jpg"
            image_rel = rel_json.with_suffix(".jpg")

        # Tìm ảnh: ưu tiên path tương đối, fallback flat search
        image_path = images_dir / image_rel
        if not image_path.exists():
            candidates = list(images_dir.rglob(image_rel.name))
            if not candidates:
                skipped["missing_image"] += 1
                continue
            image_path = candidates[0]
            image_rel = image_path.relative_to(images_dir)

        size = data.get("size") or {}
        width = int(size.get("width", 0))
        height = int(size.get("height", 0))
        if width <= 0 or height <= 0:
            width, height = _read_image_size(image_path)

        image_id = next_img_id
        next_img_id += 1
        coco["images"].append({
            "id": image_id,
            "file_name": image_rel.as_posix(),   # ← giữ subdir
            "width": width,
            "height": height,
        })

        for obj in data.get("objects", []):
            if obj.get("geometryType") not in geometry_filter:
                skipped["geometry"] += 1
                continue
            title = obj.get("classTitle", "")
            if title not in cat_to_id:
                skipped["unknown_class"] += 1
                continue
            exterior = obj.get("points", {}).get("exterior", [])
            if not exterior:
                skipped["degenerate"] += 1
                continue
            x1, y1, x2, y2 = _bbox_from_points(exterior)
            w, h = x2 - x1, y2 - y1
            if w <= 0 or h <= 0:
                skipped["degenerate"] += 1
                continue

            geom = obj.get("geometryType")
            segmentation = None
            if geom == "polygon" and len(exterior) >= 3:
                flat = []
                for p in exterior:
                    flat.extend([float(p[0]), float(p[1])])
                segmentation = [flat]
                area = _polygon_area(flat)
            else:
                area = w * h

            coco["annotations"].append({
                "id": next_ann_id,
                "image_id": image_id,
                "category_id": cat_to_id[title],
                "bbox": [x1, y1, w, h],
                "area": area,
                "iscrowd": 0,
                "segmentation": segmentation,
            })
            next_ann_id += 1

    print(f"[INFO] Supervisely → COCO: "
          f"{len(coco['images'])} ảnh, {len(coco['annotations'])} annotations")
    if skipped:
        print(f"[WARNING] Skipped: {dict(skipped)}")
    return coco


def load_coco(json_path: Path) -> dict:
    """Đọc COCO JSON → COCO dict (gần như identity, chỉ chuẩn hóa)."""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    for key in ("images", "annotations", "categories"):
        if key not in data:
            raise ValueError(f"COCO JSON thiếu key '{key}': {json_path}")
    return data


def load_yolo(
    gt_dir: Path,
    images_dir: Path,
    classes_file: Optional[Path] = None,
    categories: Optional[list[str]] = None,
) -> dict:
    """Đọc YOLO .txt folder → COCO."""
    coco = _empty_coco()

    # Categories
    if categories is None:
        if classes_file and classes_file.exists():
            categories = [
                line.strip() for line in classes_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        else:
            # Dò class id cao nhất có trong dữ liệu
            max_id = -1
            for txt in gt_dir.rglob("*.txt"):
                for line in txt.read_text(encoding="utf-8").splitlines():
                    parts = line.split()
                    if parts:
                        max_id = max(max_id, int(parts[0]))
            categories = [f"class_{i}" for i in range(max_id + 1)]
    cat_to_id = {name: i + 1 for i, name in enumerate(categories)}
    coco["categories"] = _make_categories(categories)

    next_img_id = 1
    next_ann_id = 1
    skipped = defaultdict(int)

    # Tìm ảnh
    images = sorted(
        p for p in images_dir.rglob("*") if p.suffix.lower() in IMG_EXTS
    )

    for img_path in images:
        # Label tương ứng
        try:
            rel = img_path.relative_to(images_dir)
        except ValueError:
            rel = Path(img_path.name)
        label_path = (gt_dir / rel).with_suffix(".txt")
        if not label_path.exists():
            label_path = gt_dir / (img_path.stem + ".txt")

        width, height = _read_image_size(img_path)

        image_id = next_img_id
        next_img_id += 1
        coco["images"].append({
            "id": image_id,
            "file_name": rel.as_posix(),
            "width": width,
            "height": height,
        })

        if not label_path.exists():
            continue

        for line in label_path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) != 5:
                skipped["bad_line"] += 1
                continue
            try:
                cls_id = int(parts[0])
                cx, cy, bw, bh = map(float, parts[1:])
            except ValueError:
                skipped["bad_line"] += 1
                continue

            if cls_id < 0 or cls_id >= len(categories):
                skipped["unknown_class"] += 1
                continue

            # Chuẩn hóa → pixel
            x = (cx - bw / 2) * width
            y = (cy - bh / 2) * height
            w = bw * width
            h = bh * height
            if w <= 0 or h <= 0:
                skipped["degenerate"] += 1
                continue

            coco["annotations"].append({
                "id": next_ann_id,
                "image_id": image_id,
                "category_id": cat_to_id[categories[cls_id]],
                "bbox": [x, y, w, h],
                "area": w * h,
                "iscrowd": 0,
                "segmentation": None,
            })
            next_ann_id += 1

    print(f"[INFO] YOLO → COCO: {len(coco['images'])} ảnh, "
          f"{len(coco['annotations'])} annotations, "
          f"{len(coco['categories'])} classes")
    if skipped:
        print(f"[WARNING] Skipped: {dict(skipped)}")
    return coco


def load_voc(gt_dir: Path, images_dir: Path) -> dict:
    """Đọc VOC XML folder → COCO."""
    coco = _empty_coco()
    next_img_id = 1
    next_ann_id = 1
    skipped = defaultdict(int)

    classes: set[str] = set()
    xmls = sorted(gt_dir.rglob("*.xml"))
    for xml_path in xmls:
        try:
            root = ET.parse(xml_path).getroot()
        except Exception:
            skipped["bad_xml"] += 1
            continue
        for obj in root.findall("object"):
            name = obj.findtext("name", default="").strip()
            if name:
                classes.add(name)

    categories = sorted(classes)
    cat_to_id = {name: i + 1 for i, name in enumerate(categories)}
    coco["categories"] = _make_categories(categories)

    for xml_path in xmls:
        try:
            root = ET.parse(xml_path).getroot()
        except Exception:
            skipped["bad_xml"] += 1
            continue

        fname = root.findtext("filename", default=xml_path.stem + ".jpg")
        size_el = root.find("size")
        if size_el is not None:
            width = int(size_el.findtext("width", default="0"))
            height = int(size_el.findtext("height", default="0"))
        else:
            width, height = 0, 0
        if width <= 0 or height <= 0:
            img_path = images_dir / fname
            if not img_path.exists():
                candidates = list(images_dir.rglob(fname))
                if not candidates:
                    skipped["missing_image"] += 1
                    continue
                img_path = candidates[0]
            width, height = _read_image_size(img_path)

        image_id = next_img_id
        next_img_id += 1
        coco["images"].append({
            "id": image_id, "file_name": fname,
            "width": width, "height": height,
        })

        for obj in root.findall("object"):
            name = obj.findtext("name", default="").strip()
            if name not in cat_to_id:
                skipped["unknown_class"] += 1
                continue
            bb = obj.find("bndbox")
            if bb is None:
                skipped["degenerate"] += 1
                continue
            x1 = float(bb.findtext("xmin", default="0"))
            y1 = float(bb.findtext("ymin", default="0"))
            x2 = float(bb.findtext("xmax", default="0"))
            y2 = float(bb.findtext("ymax", default="0"))
            w, h = x2 - x1, y2 - y1
            if w <= 0 or h <= 0:
                skipped["degenerate"] += 1
                continue
            coco["annotations"].append({
                "id": next_ann_id,
                "image_id": image_id,
                "category_id": cat_to_id[name],
                "bbox": [x1, y1, w, h],
                "area": w * h,
                "iscrowd": 0,
                "segmentation": None,
            })
            next_ann_id += 1

    print(f"[INFO] VOC → COCO: {len(coco['images'])} ảnh, "
          f"{len(coco['annotations'])} annotations")
    if skipped:
        print(f"[WARNING] Skipped: {dict(skipped)}")
    return coco


# --------------------------------------------------------------------------- #
#  SAVERS ← COCO dict
# --------------------------------------------------------------------------- #
def save_coco(coco: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(coco, f, ensure_ascii=False, indent=2)
    print(f"[OK] COCO JSON → {output_path}")


def save_yolo(coco: dict, output_dir: Path, image_root_in_filename: str = "") -> None:
    """COCO dict → YOLO .txt folder + classes.txt + data.yaml."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # categories: id → index (YOLO 0-indexed)
    cat_id_to_idx = {c["id"]: i for i, c in enumerate(
        sorted(coco["categories"], key=lambda x: x["id"])
    )}
    cat_names = [
        c["name"] for c in sorted(coco["categories"], key=lambda x: x["id"])
    ]

    # 1 file .txt mỗi ảnh
    anns_by_img = defaultdict(list)
    for ann in coco["annotations"]:
        anns_by_img[ann["image_id"]].append(ann)

    img_by_id = {im["id"]: im for im in coco["images"]}

    for img in coco["images"]:
        fname = img["file_name"]
        rel = Path(fname)
        txt_path = (output_dir / rel).with_suffix(".txt")
        txt_path.parent.mkdir(parents=True, exist_ok=True)

        w_img, h_img = img["width"], img["height"]
        lines = []
        for ann in anns_by_img.get(img["id"], []):
            x, y, bw, bh = ann["bbox"]
            cx = (x + bw / 2) / w_img
            cy = (y + bh / 2) / h_img
            nw = bw / w_img
            nh = bh / h_img
            cls_idx = cat_id_to_idx[ann["category_id"]]
            lines.append(f"{cls_idx} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
        txt_path.write_text("\n".join(lines), encoding="utf-8")

    # classes.txt
    (output_dir / "classes.txt").write_text(
        "\n".join(cat_names), encoding="utf-8"
    )

    # data.yaml
    yaml_text = (
        f"path: .\n"
        f"train: images\n"
        f"val: images\n"
        f"nc: {len(cat_names)}\n"
        f"names: {cat_names}\n"
    )
    (output_dir / "data.yaml").write_text(yaml_text, encoding="utf-8")

    print(f"[OK] YOLO → {output_dir}  "
          f"({len(coco['images'])} .txt, {len(cat_names)} classes)")


def save_voc(coco: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    cat_by_id = {c["id"]: c["name"] for c in coco["categories"]}
    anns_by_img = defaultdict(list)
    for ann in coco["annotations"]:
        anns_by_img[ann["image_id"]].append(ann)

    for img in coco["images"]:
        fname = img["file_name"]
        root = ET.Element("annotation")
        ET.SubElement(root, "filename").text = fname
        size_el = ET.SubElement(root, "size")
        ET.SubElement(size_el, "width").text = str(img["width"])
        ET.SubElement(size_el, "height").text = str(img["height"])
        ET.SubElement(size_el, "depth").text = "3"

        for ann in anns_by_img.get(img["id"], []):
            x, y, w, h = ann["bbox"]
            obj_el = ET.SubElement(root, "object")
            ET.SubElement(obj_el, "name").text = cat_by_id[ann["category_id"]]
            bb = ET.SubElement(obj_el, "bndbox")
            ET.SubElement(bb, "xmin").text = str(int(x))
            ET.SubElement(bb, "ymin").text = str(int(y))
            ET.SubElement(bb, "xmax").text = str(int(x + w))
            ET.SubElement(bb, "ymax").text = str(int(y + h))

        out_path = (output_dir / fname).with_suffix(".xml")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        ET.ElementTree(root).write(out_path, encoding="utf-8", xml_declaration=True)

    print(f"[OK] VOC → {output_dir} ({len(coco['images'])} .xml)")


def save_supervisely(coco: dict, output_dir: Path) -> None:
    """COCO → Supervisely (giữ subdir: a/foo.jpg → output/a/foo.jpg.json)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    cat_by_id = {c["id"]: c["name"] for c in coco["categories"]}
    anns_by_img = defaultdict(list)
    for ann in coco["annotations"]:
        anns_by_img[ann["image_id"]].append(ann)

    for img in coco["images"]:
        objects = []
        for i, ann in enumerate(anns_by_img.get(img["id"], [])):
            x, y, w, h = ann["bbox"]
            if ann.get("segmentation"):
                seg = ann["segmentation"][0]
                pts = [[seg[j], seg[j + 1]] for j in range(0, len(seg), 2)]
                geom = "polygon"
            else:
                pts = [[x, y], [x + w, y + h]]
                geom = "rectangle"
            objects.append({
                "id": i,
                "classTitle": cat_by_id[ann["category_id"]],
                "geometryType": geom,
                "points": {"exterior": pts, "interior": []},
            })
        data = {
            "description": "",
            "tags": [],
            "size": {"width": img["width"], "height": img["height"]},
            "objects": objects,
        }

        # GIỮ NGUYÊN subdir: "a/foo.jpg" → "output_dir/a/foo.jpg.json"
        fname = img["file_name"]
        out_path = output_dir / (fname + ".json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    print(f"[OK] Supervisely → {output_dir} ({len(coco['images'])} .json)")

def verify_alignment(coco: dict, images_dir: Path) -> bool:
    """Kiểm tra mỗi entry COCO có ảnh tương ứng trong images_dir."""
    missing: list[str] = []
    matched = 0
    for img in coco["images"]:
        fname = img["file_name"]
        if (images_dir / fname).exists():
            matched += 1
        else:
            # fallback flat
            if list(images_dir.rglob(Path(fname).name)):
                matched += 1
            else:
                missing.append(fname)

    total = len(coco["images"])
    print(f"\n[VERIFY] Ảnh khớp: {matched}/{total}")
    if missing:
        print(f"[WARNING] {len(missing)} ảnh không tìm thấy trong {images_dir}:")
        for m in missing[:10]:
            print(f"         - {m}")
        if len(missing) > 10:
            print(f"         ... và {len(missing) - 10} file khác")
        return False
    print("[OK] Tất cả ảnh trong GT đều khớp với folder images.")
    return True


def verify_gt_filenames(coco: dict, output_dir: Path, output_format: str) -> bool:
    """Kiểm tra mỗi ảnh trong COCO có file GT tương ứng ở output."""
    missing: list[str] = []

    if output_format == "supervisely":
        for img in coco["images"]:
            fname = img["file_name"]
            p = output_dir / (fname + ".json")
            if not p.exists():
                missing.append(str(p))
    elif output_format == "yolo":
        for img in coco["images"]:
            p = (output_dir / img["file_name"]).with_suffix(".txt")
            if not p.exists():
                missing.append(str(p))
    elif output_format == "voc":
        for img in coco["images"]:
            p = (output_dir / img["file_name"]).with_suffix(".xml")
            if not p.exists():
                missing.append(str(p))
    else:  # coco — 1 file duy nhất
        return True

    if missing:
        print(f"[WARNING] {len(missing)} file GT thiếu ở output:")
        for m in missing[:10]:
            print(f"         - {m}")
        return False
    print(f"[OK] Tất cả {len(coco['images'])} file GT đã được ghi đúng tên.")
    return True   

# --------------------------------------------------------------------------- #
#  CLI
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert giữa các format annotation. Standard = COCO JSON."
    )
    parser.add_argument("--source", required=True, type=Path,
                        help="Folder (hoặc file .json cho COCO)")
    parser.add_argument("--source-format", required=True,
                        choices=["supervisely", "datasetninja", "coco", "yolo", "voc"])
    parser.add_argument("--images", type=Path, default=None,
                        help="Folder ảnh (bắt buộc cho supervisely/yolo/voc)")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--output-format", required=True,
                        choices=["coco", "yolo", "voc", "supervisely"],
                        default="coco")
    parser.add_argument("--categories", nargs="+", default=None,
                        help="Danh sách tên class theo thứ tự (override auto-detect)")
    parser.add_argument("--gt-geometry", nargs="+",
                        choices=["rectangle", "polygon", "line"],
                        default=["rectangle"])
    parser.add_argument("--classes-file", type=Path, default=None,
                        help="classes.txt cho YOLO loader")
    parser.add_argument("--split", default=None,
                        help="Tên split, ảnh hưởng tên file COCO (instances_<split>.json)")
    args = parser.parse_args()

    # 1. Load → COCO dict
    sf = args.source_format
    if sf in ("supervisely", "datasetninja"):
        if args.images is None:
            print("[ERROR] --images bắt buộc cho supervisely", file=sys.stderr)
            return 1
        coco = load_supervisely(
            args.source, args.images,
            geometry_filter=tuple(args.gt_geometry),
            categories=args.categories,
        )
    elif sf == "coco":
        coco = load_coco(args.source)
    elif sf == "yolo":
        if args.images is None:
            print("[ERROR] --images bắt buộc cho yolo", file=sys.stderr)
            return 1
        coco = load_yolo(
            args.source, args.images,
            classes_file=args.classes_file,
            categories=args.categories,
        )
    elif sf == "voc":
        if args.images is None:
            print("[ERROR] --images bắt buộc cho voc", file=sys.stderr)
            return 1
        coco = load_voc(args.source, args.images)

    # 2. Save
    of = args.output_format
    if of == "coco":
        fname = f"instances_{args.split}.json" if args.split else "instances.json"
        save_coco(coco, args.output / fname)
    elif of == "yolo":
        save_yolo(coco, args.output)
    elif of == "voc":
        save_voc(coco, args.output)
    elif of == "supervisely":
        save_supervisely(coco, args.output)

    # 3. Verify tên file khớp
    if args.images is not None:
        ok_imgs = verify_alignment(coco, args.images)
    else:
        ok_imgs = True
    ok_gt = verify_gt_filenames(coco, args.output, of)

    if not (ok_imgs and ok_gt):
        print("\n[WARNING] Convert hoàn tất nhưng có file không khớp. "
              "Kiểm tra tên ảnh và cấu trúc subdir.", file=sys.stderr)
        return 2

    print("[OK] Conversion hoàn tất.")
    return 0


if __name__ == "__main__":
    sys.exit(main())