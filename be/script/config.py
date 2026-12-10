from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PipelineConfig:
    """Configuration for PreLabelPipeline."""

    model: str
    images_dir: str | Path
    output_dir: str | Path
    gt_path: str | Path | None = None
    ann_format: str = "yolo"
    gt_geometry: list[str] = field(default_factory=lambda: ["rectangle"])
    class_map_path: str | Path | None = None
    skip_missing_gt: bool = True
    framework: str = "ultralytics"
    conf_threshold: float = 0.25
    iou_threshold: float = 0.7
    correction_iou: float = 0.5
    device: str = "cuda"
