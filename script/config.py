"""Cấu hình mặc định cho pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class PipelineConfig:
    """Toàn bộ tham số có thể override qua CLI."""

    model_path: str
    input_path: Path
    output_dir: Path

    gt_path: Optional[Path] = None
    gt_skip_missing: bool = True
    gt_geometry: tuple[str, ...] = ("rectangle",)   # ← THÊM
    class_map: Optional[dict[str, int]] = None       # ← THÊM

    # Framework & annotation
    framework: str = "ultralytics"          # ultralytics | torchvision | custom
    ann_format: str = "yolo"                # yolo | coco | voc
    map_backend: str = "torchmetrics"       # torchmetrics | pycocotools
    correction_iou: float = 0.5

    # Inference
    batch_size: int = 16
    conf_threshold: float = 0.25
    iou_threshold: float = 0.7
    device: str = "cuda"                    # cuda | cpu

    # Output subdirectories (sẽ được tạo dưới output_dir)
    prelabel_subdir: str = "{model_name}_prelabel"
    output_subdir: str = "{model_name}_output"
    preview_subdir: str = "{model_name}_preview_label"
    log_filename: str = "{model_name}_pipeline.log"

    # Nội bộ
    temp_dir: Optional[Path] = None
    error_log: list = field(default_factory=list)

    def model_name(self) -> str:
        """Lấy tên model từ path (bỏ phần mở rộng)."""
        return Path(self.model_path).stem