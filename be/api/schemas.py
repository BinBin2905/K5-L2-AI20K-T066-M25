from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator, model_validator


class HealthResponse(BaseModel):
    status: str
    cuda_available: bool
    gpu_name: str | None = None
    version: str


class ModelInfo(BaseModel):
    name: str
    size_mb: float
    type: Literal["rtdetr", "yolo"]


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


class UploadMeta(BaseModel):
    upload_id: str
    kind: Literal["images", "gt"]
    name: str
    created_at: str
    num_files: int
    total_mb: float
    linked_upload_id: str | None = None


class UploadResponse(BaseModel):
    upload_id: str
    kind: Literal["images", "gt"]
    name: str
    num_files: int
    total_mb: float
    sample_files: list[str]
    skipped: int = 0
    linked_upload_id: str | None = None


class UploadPairResponse(BaseModel):
    images: UploadResponse
    gt: UploadResponse


class UploadDetailResponse(UploadMeta):
    sample_files: list[str]


class UploadFileItem(BaseModel):
    name: str
    size_kb: float
    url: str


class UploadFilesResponse(BaseModel):
    total: int
    items: list[UploadFileItem]


class JobCreateRequest(BaseModel):
    models: list[str] = Field(..., min_length=1)
    images_upload_id: str
    gt_upload_id: str | None = None
    ann_format: Literal["yolo", "coco", "voc", "supervisely", "datasetninja"] | None = None
    gt_geometry: list[str] = Field(default_factory=lambda: ["rectangle"])
    class_map: dict[str, int] | None = None
    skip_missing_gt: bool | None = None
    include_missing_gt: bool | None = None
    conf_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    iou_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    correction_iou: float = Field(default=0.5, ge=0.0, le=1.0)
    device: str = "cuda"
    framework: str = "ultralytics"

    @field_validator("models")
    @classmethod
    def check_models_non_empty(cls, v: list[str]) -> list[str]:
        cleaned = [m.strip() for m in v if m and m.strip()]
        if not cleaned:
            raise ValueError("models phải chứa ít nhất 1 model hợp lệ")
        return cleaned

    @model_validator(mode="after")
    def resolve_skip_missing_gt(self) -> "JobCreateRequest":
        if self.skip_missing_gt is not None and self.include_missing_gt is not None:
            if self.skip_missing_gt == self.include_missing_gt:
                raise ValueError("skip_missing_gt và include_missing_gt xung đột nhau")
        elif self.skip_missing_gt is None and self.include_missing_gt is not None:
            self.skip_missing_gt = not self.include_missing_gt
        elif self.skip_missing_gt is None:
            self.skip_missing_gt = True
        return self


class JobBrief(BaseModel):
    job_id: str
    model: str
    status: str


class JobCreateResponse(BaseModel):
    group_id: str
    jobs: list[JobBrief]


class JobProgress(BaseModel):
    done: int
    total: int
    percent: float


class JobCounters(BaseModel):
    processed: int
    failed: int
    missing_gt: int


class JobErrorInfo(BaseModel):
    message: str
    traceback: str | None = None


class JobListItem(BaseModel):
    job_id: str
    group_id: str
    model: str
    status: str
    created_at: str
    mAP: float | None = None


class JobDetailResponse(BaseModel):
    job_id: str
    group_id: str
    model: str
    status: str
    progress: JobProgress
    counters: JobCounters
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    config: dict[str, Any]
    warnings: list[str]
    error: JobErrorInfo | None = None


class PreviewCompareRequest(BaseModel):
    class_names: dict[str, str] | None = None
