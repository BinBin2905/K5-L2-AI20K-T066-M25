#!/usr/bin/env python3
"""Entry point CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from config import PipelineConfig
from runners import RUNNERS
from pipeline import PreLabelPipeline


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--framework", default="ultralytics",
                   choices=tuple(RUNNERS))
    p.add_argument("--ann-format", default="yolo",
                   choices=["yolo", "coco", "voc", "supervisely", "datasetninja"])
    p.add_argument("--map-backend", default="torchmetrics",
                   choices=["torchmetrics", "pycocotools"])
    p.add_argument("--correction-iou", type=float, default=0.5)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--conf-threshold", type=float, default=0.25)
    p.add_argument("--eval-conf", type=float, default=0.001)
    p.add_argument("--iou-threshold", type=float, default=0.7)
    p.add_argument("--device", default="cuda")
    p.add_argument("--gt", type=Path, default=None)
    p.add_argument("--skip-missing-gt", action="store_true", default=True)
    p.add_argument("--include-missing-gt", dest="skip_missing_gt",
                   action="store_false")
    p.add_argument("--gt-geometry", nargs="+",
                   choices=["rectangle", "polygon", "line"],
                   default=["rectangle"])
    p.add_argument("--class-map", type=Path, default=None,
                   help="JSON {gt_name: model_id} — override auto-map từ classes.txt")
    p.add_argument("--categories", nargs="+", default=None,
                   help="Thứ tự / danh sách class cho convert (không bắt buộc)")
    p.add_argument("--classes", nargs="+", default=None,
                   help="Chỉ prelabel + đánh giá các class này (vd: car truck person). "
                        "Có GT dùng tên hoặc ID GT. Không GT dùng lớp của model. "
                        "Class khai báo không có trong model sẽ log + ghi JSON.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    cfg = PipelineConfig(
        model_path=args.model, input_path=args.input, output_dir=args.output,
        framework=args.framework, ann_format=args.ann_format,
        map_backend=args.map_backend, correction_iou=args.correction_iou,
        batch_size=args.batch_size, conf_threshold=args.conf_threshold,
        eval_conf=args.eval_conf, iou_threshold=args.iou_threshold,
        device=args.device, gt_path=args.gt,
        gt_skip_missing=args.skip_missing_gt,
        gt_geometry=tuple(args.gt_geometry),
        class_map=(json.loads(args.class_map.read_text())
                   if args.class_map else None),
        categories=args.categories,
        classes=args.classes,
    )
    pipeline = PreLabelPipeline(cfg)
    try:
        pipeline.prepare()
        summary = pipeline.run()
    except KeyboardInterrupt:
        pipeline.log.warning("Ctrl+C")
        return 130
    except Exception as exc:
        import traceback
        pipeline.log.error(f"Pipeline thất bại: {exc!r}")
        pipeline.log.error("TRACEBACK:\n" + traceback.format_exc())
        return 1
    print("\n=== KẾT QUẢ ===")
    for k, v in summary.items():
        print(f"{k:20s}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())