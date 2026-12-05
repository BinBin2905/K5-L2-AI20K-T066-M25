#!/usr/bin/env python3
"""Entry point CLI cho pipeline pre-label & đánh giá model."""

from __future__ import annotations

import argparse
from html import parser
import json
import sys
from pathlib import Path

from config import PipelineConfig
from pipeline import PreLabelPipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline pre-label và đánh giá model object detection."
    )
    parser.add_argument(
        "--model", required=True,
        help="Tên hoặc đường dẫn đến model (vd: yolov8n.pt)",
    )
    parser.add_argument(
        "--input", required=True, type=Path,
        help="Thư mục hoặc file .zip chứa ảnh",
    )
    parser.add_argument(
        "--output", required=True, type=Path,
        help="Thư mục output",
    )

    # Tùy chọn nâng cao
    parser.add_argument(
        "--framework", default="ultralytics",
        choices=["ultralytics", "torchvision", "custom"],
    )
    parser.add_argument(
        "--ann-format", default="yolo",
        choices=["yolo", "coco", "voc"],
    )
    parser.add_argument(
        "--map-backend", default="torchmetrics",
        choices=["torchmetrics", "pycocotools"],
    )
    parser.add_argument("--correction-iou", type=float, default=0.5)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--conf-threshold", type=float, default=0.25)
    parser.add_argument("--iou-threshold", type=float, default=0.7)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--gt", type=Path, default=None,
    help="Folder chứa GT, hoặc file COCO .json")
    parser.add_argument("--skip-missing-gt", action="store_true", default=True,
        help="Bỏ qua ảnh không có GT khi tính mAP/correction (mặc định: bật)")
    parser.add_argument("--include-missing-gt", dest="skip_missing_gt",
        action="store_false",
        help="Coi ảnh thiếu GT là ảnh không có object (mọi prediction = FP)")

    parser.add_argument(
        "--gt-geometry",
        nargs="+",
        default=["rectangle"],
        choices=["rectangle", "polygon", "line"],
        help=(
            "Loại geometry trong Supervisely được coi là detection GT. "
            "Mặc định chỉ 'rectangle' (bbox 2D). Polygon/line sẽ được "
            "convert sang bbox bao quanh — chỉ dùng khi model được train "
            "cho các class đó."
        ),
    )
    parser.add_argument(
        "--class-map",
        type=Path, default=None,
        help="File JSON map {classTitle: model_class_id}.",
    )
    
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    cfg = PipelineConfig(
        model_path=args.model,
        input_path=args.input,
        output_dir=args.output,
        framework=args.framework,
        ann_format=args.ann_format, 
        map_backend=args.map_backend,
        correction_iou=args.correction_iou,
        batch_size=args.batch_size,
        conf_threshold=args.conf_threshold,
        iou_threshold=args.iou_threshold,
        device=args.device,
        gt_path=args.gt,
        gt_skip_missing=args.skip_missing_gt,
        gt_geometry=tuple(args.gt_geometry),
        class_map=(
            json.loads(args.class_map.read_text()) if args.class_map else None
        ),
    )

    pipeline = PreLabelPipeline(cfg)

    try:
        pipeline.prepare()
        summary = pipeline.run()
    except KeyboardInterrupt:
        pipeline.log.warning("Ctrl+C — thoát graceful.")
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