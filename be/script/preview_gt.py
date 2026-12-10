import argparse
import json
import sys
from pathlib import Path

import cv2

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def find_ann_file(gt_dir: Path, img_path: Path, images_dir: Path) -> Path | None:
    relative_path = img_path.relative_to(images_dir)
    candidates = [
        gt_dir / f"{relative_path.as_posix()}.json",
        gt_dir / relative_path.with_suffix(".json"),
        gt_dir / f"{img_path.name}.json",
        gt_dir / f"{img_path.stem}.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    matches = list(gt_dir.rglob(f"{img_path.stem}*.json"))
    return matches[0] if len(matches) == 1 else None


def draw_gt_boxes(img, ann_file: Path | None):
    canvas = img.copy()
    if ann_file and ann_file.exists():
        with open(ann_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        for obj in data.get("objects", []):
            if obj.get("geometryType") != "rectangle":
                continue
            pts = obj.get("points", {}).get("exterior", [])
            if len(pts) < 2:
                continue
            xs = [int(round(float(p[0]))) for p in pts]
            ys = [int(round(float(p[1]))) for p in pts]
            x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
            label = str(obj.get("classTitle", ""))
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 200, 0), 2)
            cv2.putText(canvas, f"GT: {label}", (x1, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 0), 1)
    return canvas


def draw_prelabel_boxes(img, txt_file: Path | None, class_names: dict[str, str]):
    canvas = img.copy()
    h, w = canvas.shape[:2]
    if txt_file and txt_file.exists():
        for line in txt_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) < 5:
                continue
            cls_id = parts[0]
            xc, yc, bw, bh = [float(x) for x in parts[1:5]]
            conf = float(parts[5]) if len(parts) >= 6 else None
            x1 = int((xc - bw / 2.0) * w)
            y1 = int((yc - bh / 2.0) * h)
            x2 = int((xc + bw / 2.0) * w)
            y2 = int((yc + bh / 2.0) * h)
            name = class_names.get(cls_id, cls_id)
            text = f"{name} {conf:.2f}" if conf is not None else name
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 100, 255), 2)
            cv2.putText(canvas, text, (x1, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 100, 255), 1)
    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate side-by-side GT vs Prelabel preview images.")
    parser.add_argument("--gt", required=True, help="Ground truth directory (Supervisely JSON)")
    parser.add_argument("--images", required=True, help="Images directory")
    parser.add_argument("--output", required=True, help="Output preview_compare directory")
    parser.add_argument("--preview-with-prelabel", action="store_true", help="Include prelabel boxes")
    parser.add_argument("--prelabel", default=None, help="Prelabel .txt directory")
    parser.add_argument("--class-names", default=None, help="Optional JSON file mapping class id to name")
    args = parser.parse_args()

    gt_dir = Path(args.gt)
    img_dir = Path(args.images)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    class_names: dict[str, str] = {}
    if args.class_names:
        cn_path = Path(args.class_names)
        if cn_path.exists():
            class_names = {str(k): str(v) for k, v in json.loads(cn_path.read_text(encoding="utf-8")).items()}

    images = sorted([p for p in img_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
    if not images:
        print(f"No images found in {img_dir}", file=sys.stderr)
        return 1

    prelabel_dir = Path(args.prelabel) if args.prelabel else None

    for img_path in images:
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        relative_path = img_path.relative_to(img_dir)
        ann_file = find_ann_file(gt_dir, img_path, img_dir)
        left = draw_gt_boxes(img, ann_file)
        if args.preview_with_prelabel and prelabel_dir is not None:
            txt_file = (prelabel_dir / relative_path).with_suffix(".txt")
            right = draw_prelabel_boxes(img, txt_file, class_names)
            combined = cv2.hconcat([left, right])
        else:
            combined = left
        output_file = (out_dir / relative_path).with_suffix(".jpg")
        output_file.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(output_file), combined):
            raise OSError(f"Could not write preview image: {output_file}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
