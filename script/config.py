"""Cấu hình mặc định cho pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


def validate_thresholds(eval_conf, conf_threshold):
    if not 0 <= eval_conf <= conf_threshold <= 1:
        raise ValueError("Require 0 <= eval_conf <= conf_threshold <= 1")


@dataclass
class PipelineConfig:
    """Toàn bộ tham số có thể override qua CLI."""

    model_path: str
    input_path: Path
    output_dir: Path

    gt_path: Optional[Path] = None
    gt_skip_missing: bool = True
    gt_geometry: tuple[str, ...] = ("rectangle",)
    class_map: Optional[dict[str, int]] = None   # {gt_name: model_id} — explicit map
    categories: Optional[list[str]] = None        # thứ tự class cho convert (nếu auto không đủ)
    classes: Optional[list[str]] = None           # ← THÊM: class filter cho prelabel + GT

    framework: str = "ultralytics"
    ann_format: str = "yolo"
    map_backend: str = "torchmetrics"             # kept for backend compat
    correction_iou: float = 0.5

    batch_size: int = 16                          # kept for backend compat
    conf_threshold: float = 0.25
    eval_conf: float = 0.001
    iou_threshold: float = 0.7
    device: str = "cuda"
    per_class_ap50_75: bool = True

    prelabel_subdir: str = "{model_name}_prelabel"
    output_subdir: str = "{model_name}_output"
    preview_subdir: str = "{model_name}_preview_label"
    log_filename: str = "{model_name}_pipeline.log"

    temp_dir: Optional[Path] = None
    error_log: list = field(default_factory=list)

    def __post_init__(self):
        validate_thresholds(self.eval_conf, self.conf_threshold)

    def model_name(self) -> str:
        return Path(self.model_path).stem