# Response GET /compare.
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from backend_api.schemas.common import Warning


class CorrectionOps(BaseModel):
    class_fix: Optional[int] = None
    box_fix: Optional[int] = None
    delete: Optional[int] = None
    add: Optional[int] = None


class CompareJob(BaseModel):
    job_id: str
    model: str
    mAP: Optional[float] = None
    mAP_50: Optional[float] = None
    mAP_75: Optional[float] = None
    mAP_small: Optional[float] = None
    mAP_medium: Optional[float] = None
    mAP_large: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    latency_ms: Optional[float] = None
    latency_median_ms: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    fps: Optional[float] = None
    correction_rate: Optional[float] = None
    correction_ops: CorrectionOps
    total_time_sec: Optional[float] = None
    target_classes: Optional[list[str]] = None
    per_class: dict[str, Optional[dict[str, Any]]] = Field(default_factory=dict)


class CompareDelta(BaseModel):
    mAP: Optional[float] = None
    mAP_50: Optional[float] = None
    mAP_75: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    latency_ms: Optional[float] = None
    fps: Optional[float] = None
    correction_rate: Optional[float] = None


class CompareResponse(BaseModel):
    jobs: list[CompareJob]
    delta: dict[str, CompareDelta]
    warnings: list[Warning] = Field(default_factory=list)
