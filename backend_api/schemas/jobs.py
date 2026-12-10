# JobCreateRequest và các response của /jobs.
from __future__ import annotations

import re
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from backend_api.core import MAX_CLASSES
from backend_api.schemas.common import ImagePage, Warning

_DEVICE_RE = re.compile(r"^(cuda(:\d+)?|cpu|mps)$")


class JobCreateRequest(BaseModel):
    models: list[str] = Field(..., min_length=1, max_length=2)
    images_upload_id: str
    gt_upload_id: Optional[str] = None
    classes: Optional[list] = None
    class_map: Optional[dict[str, int]] = None
    skip_missing_gt: bool = True
    conf_threshold: float = 0.25
    eval_conf: float = 0.001
    iou_threshold: float = 0.7
    correction_iou: float = 0.5
    device: str = "cuda"
    framework: str = "ultralytics"

    @field_validator("models")
    @classmethod
    def _models(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("các model phải khác nhau")
        return value

    @field_validator("classes")
    @classmethod
    def _classes(cls, value: Optional[list]) -> Optional[list[str]]:
        if value is None:
            return None
        if not isinstance(value, list):
            raise ValueError("classes phải là mảng")
        if len(value) > MAX_CLASSES:
            raise ValueError(f"tối đa {MAX_CLASSES} phần tử")
        out: list[str] = []
        seen: set[str] = set()
        for item in value:
            if isinstance(item, bool) or not isinstance(item, (str, int)):
                raise ValueError("mỗi phần tử phải là tên hoặc ID (số hoặc chuỗi)")
            text = str(item).strip()
            if not text:
                continue
            if len(text) > 64:
                raise ValueError("mỗi class tối đa 64 ký tự")
            key = text.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(text)
        return out or None

    @field_validator("class_map")
    @classmethod
    def _class_map(cls, value: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        if value is None:
            return None
        cleaned: dict[str, int] = {}
        for key, item in value.items():
            name = str(key).strip()
            if not name:
                raise ValueError("tên class trong class_map không được rỗng")
            if isinstance(item, bool) or not isinstance(item, int) or item < 0:
                raise ValueError("model_id phải là số nguyên >= 0")
            cleaned[name] = item
        return cleaned

    @field_validator("conf_threshold", "eval_conf", "iou_threshold", "correction_iou")
    @classmethod
    def _unit(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("phải nằm trong [0, 1]")
        return value

    @field_validator("device")
    @classmethod
    def _device(cls, value: str) -> str:
        if not _DEVICE_RE.match(value):
            raise ValueError("device phải là cuda, cuda:N, cpu hoặc mps")
        return value

    @field_validator("framework")
    @classmethod
    def _framework(cls, value: str) -> str:
        if value != "ultralytics":
            raise ValueError("framework chỉ hỗ trợ ultralytics")
        return value


class JobConfig(BaseModel):
    model: str
    images_upload_id: str
    gt_upload_id: Optional[str] = None
    classes: Optional[list[str]] = None
    class_map: Optional[dict[str, int]] = None
    skip_missing_gt: bool
    conf_threshold: float
    eval_conf: float
    iou_threshold: float
    correction_iou: float
    device: str
    framework: str


class CreatedJob(BaseModel):
    job_id: str
    model: str
    status: str


class JobCreateResponse(BaseModel):
    group_id: str
    jobs: list[CreatedJob]


class MetricsBrief(BaseModel):
    mAP: Optional[float] = None
    mAP_50: Optional[float] = None
    mAP_75: Optional[float] = None
    latency_ms: Optional[float] = None
    correction_rate: Optional[float] = None


class JobListItem(BaseModel):
    job_id: str
    group_id: str
    model: str
    status: str
    created_at: str
    images_upload_id: str
    gt_upload_id: Optional[str] = None
    classes: Optional[list[str]] = None
    metrics_brief: Optional[MetricsBrief] = None


class JobListResponse(BaseModel):
    jobs: list[JobListItem]


class JobProgress(BaseModel):
    done: int
    total: int
    percent: float


class JobCounters(BaseModel):
    processed: int = 0
    failed: int = 0
    missing_gt: int = 0


class JobErrorBody(BaseModel):
    message: str
    traceback: Optional[str] = None


class JobDetailResponse(BaseModel):
    job_id: str
    group_id: str
    model: str
    status: str
    progress: JobProgress
    counters: JobCounters
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    config: JobConfig
    warnings: list[Warning]
    error: Optional[JobErrorBody] = None


class JobResultResponse(BaseModel):
    summary: dict[str, Any]
    per_image: list[dict[str, Any]]
    errors: list[dict[str, Any]]
    class_resolution: Optional[dict[str, Any]] = None


class LogResponse(BaseModel):
    lines: list[str]


class JobPatchRequest(BaseModel):
    label: Optional[str] = None
    note: Optional[str] = None
    series_id: Optional[str] = None  # null = gỡ khỏi series

class JobImagesResponse(ImagePage):
    pass
