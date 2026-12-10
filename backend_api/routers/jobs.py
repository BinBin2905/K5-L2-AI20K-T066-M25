from __future__ import annotations

import re
from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator
from fastapi import APIRouter, Depends, Query,Response
from backend_api.core import MAX_CLASSES,require_id
from backend_api.schemas.common import ImagePage, Warning
from backend_api.schemas import JobPatchRequest ,OkResponse, JobListResponse, JobDetailResponse, JobCreateRequest
from backend_api.schemas.jobs import JobCreateResponse
from backend_api.core import get_services

_DEVICE_RE = re.compile(r"^(cuda(:\d+)?|cpu|mps)$")
_SLOT_RE = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
router = APIRouter()

class ModelSpec(BaseModel):
    """Một phần tử trong models[]."""
    model: Optional[str] = None
    job_id: Optional[str] = None
    slot: Optional[str] = None
    class_map: Optional[dict[str, int]] = None
    label: Optional[str] = None

    @field_validator("slot")
    @classmethod
    def _slot(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not _SLOT_RE.match(v):
            raise ValueError("slot phải khớp ^[A-Za-z0-9_-]{1,16}$")
        return v

    @field_validator("class_map")
    @classmethod
    def _cm(cls, v: Optional[dict[str, int]]) -> Optional[dict[str, int]]:
        if v is None:
            return None
        out: dict[str, int] = {}
        for k, item in v.items():
            name = str(k).strip()
            if not name:
                raise ValueError("tên class trong class_map không được rỗng")
            if isinstance(item, bool) or not isinstance(item, int) or item < 0:
                raise ValueError("model_id phải là số nguyên >= 0")
            out[name] = item
        return out


# class JobCreateRequest(BaseModel):
#     models: list[Union[str, ModelSpec]] = Field(..., min_length=1, max_length=2)
#     images_upload_id: Optional[str] = None
#     gt_upload_id: Optional[str] = None
#     classes: Optional[list] = None
#     class_map: Optional[dict[str, int]] = None
#     skip_missing_gt: bool = True
#     conf_threshold: float = 0.25
#     eval_conf: float = 0.001
#     iou_threshold: float = 0.7
#     correction_iou: float = 0.5
#     device: str = "cuda"
#     framework: str = "ultralytics"
#     series_id: Optional[str] = None
#     round_label: Optional[str] = None
#     note: Optional[str] = None
#     from_job_id: Optional[str] = None

#     @field_validator("classes")
#     @classmethod
#     def _classes(cls, v):
#         if v is None: return None
#         if not isinstance(v, list): raise ValueError("classes phải là mảng")
#         if len(v) > MAX_CLASSES: raise ValueError(f"tối đa {MAX_CLASSES} phần tử")
#         out, seen = [], set()
#         for item in v:
#             if isinstance(item, bool) or not isinstance(item, (str, int)):
#                 raise ValueError("mỗi phần tử phải là tên hoặc ID")
#             text = str(item).strip()
#             if not text: continue
#             if len(text) > 64: raise ValueError("mỗi class tối đa 64 ký tự")
#             k = text.lower()
#             if k in seen: continue
#             seen.add(k); out.append(text)
#         return out or None

#     @field_validator("class_map")
#     @classmethod
#     def _class_map(cls, v):
#         return ModelSpec._cm(v) if v is not None else None

#     @field_validator("conf_threshold", "eval_conf", "iou_threshold", "correction_iou")
#     @classmethod
#     def _unit(cls, v):
#         if not 0.0 <= v <= 1.0: raise ValueError("phải nằm trong [0, 1]")
#         return v

#     @field_validator("device")
#     @classmethod
#     def _device(cls, v):
#         if not _DEVICE_RE.match(v): raise ValueError("device phải là cuda, cuda:N, cpu hoặc mps")
#         return v

#     @field_validator("framework")
#     @classmethod
#     def _framework(cls, v):
#         if v != "ultralytics": raise ValueError("framework chỉ hỗ trợ ultralytics")
#         return v


# class DatasetSnapshot(BaseModel):
#     images_upload_id: Optional[str] = None
#     images_name: Optional[str] = None
#     images_hash: Optional[str] = None
#     images_revision: Optional[int] = None
#     gt_upload_id: Optional[str] = None
#     gt_name: Optional[str] = None
#     gt_hash: Optional[str] = None
#     gt_revision: Optional[int] = None


# class ModelSnapshot(BaseModel):
#     name: str
#     display_name: Optional[str] = None
#     type: Optional[str] = None
#     sha256: Optional[str] = None
#     size: Optional[int] = None


# class JobConfig(BaseModel):
#     model: str
#     images_upload_id: Optional[str] = None
#     gt_upload_id: Optional[str] = None
#     classes: Optional[list[str]] = None
#     class_map: Optional[dict[str, int]] = None
#     skip_missing_gt: bool
#     conf_threshold: float
#     eval_conf: float
#     iou_threshold: float
#     correction_iou: float
#     device: str
#     framework: str


# class CreatedJob(BaseModel):
#     job_id: str
#     model: str
#     status: str
#     slot: Optional[str] = None


# class JobCreateResponse(BaseModel):
#     group_id: str
#     series_id: Optional[str] = None
#     round: Optional[int] = None
#     jobs: list[CreatedJob]


# class MetricsBrief(BaseModel):
#     mAP: Optional[float] = None
#     mAP_50: Optional[float] = None
#     mAP_75: Optional[float] = None
#     latency_ms: Optional[float] = None
#     correction_rate: Optional[float] = None


# class JobListItem(BaseModel):
#     job_id: str
#     group_id: str
#     model: str
#     status: str
#     created_at: str
#     images_upload_id: Optional[str] = None
#     gt_upload_id: Optional[str] = None
#     classes: Optional[list[str]] = None
#     metrics_brief: Optional[MetricsBrief] = None
#     series_id: Optional[str] = None
#     round: Optional[int] = None
#     slot: Optional[str] = None
#     label: Optional[str] = None
#     queue_position: Optional[int] = None


# class JobListResponse(BaseModel):
#     total: int
#     items: list[JobListItem]


# class JobProgress(BaseModel):
#     done: int
#     total: int
#     percent: float


# class JobCounters(BaseModel):
#     processed: int = 0
#     failed: int = 0
#     missing_gt: int = 0


# class JobErrorBody(BaseModel):
#     message: str
#     traceback: Optional[str] = None


# class JobDetailResponse(BaseModel):
#     job_id: str
#     group_id: str
#     model: str
#     status: str
#     progress: JobProgress
#     counters: JobCounters
#     started_at: Optional[str] = None
#     finished_at: Optional[str] = None
#     config: JobConfig
#     dataset: Optional[DatasetSnapshot] = None
#     model_snapshot: Optional[ModelSnapshot] = Field(None, alias="model_meta")
#     series_id: Optional[str] = None
#     round: Optional[int] = None
#     slot: Optional[str] = None
#     label: Optional[str] = None
#     note: Optional[str] = None
#     warnings: list[Warning]
#     error: Optional[JobErrorBody] = None

#     model_config = {"populate_by_name": True}


# class JobResultResponse(BaseModel):
#     summary: dict[str, Any]
#     per_image: list[dict[str, Any]]
#     errors: list[dict[str, Any]]
#     class_resolution: Optional[dict[str, Any]] = None


# class JobPatchRequest(BaseModel):
#     label: Optional[str] = None
#     note: Optional[str] = None
#     series_id: Optional[str] = None  # null = gỡ khỏi series


# class LogResponse(BaseModel):
#     lines: list[str]


# class JobImagesResponse(ImagePage):

#     pass

@router.get("/jobs", response_model=JobListResponse)
def list_jobs(
    series_id: Optional[str] = Query(None),
    group_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    model: Optional[str] = Query(None),
    images_upload_id: Optional[str] = Query(None),
    gt_upload_id: Optional[str] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    svc=Depends(get_services),
) -> dict:
    return svc.jobs.list_jobs(series_id, group_id, status, model,
                              images_upload_id, gt_upload_id, offset, limit)


@router.patch("/jobs/{job_id}", response_model=JobDetailResponse)
def patch_job(job_id: str = Depends(require_id("job_id")),
              body: JobPatchRequest = ...,
              svc=Depends(get_services)) -> dict:
    return svc.jobs.patch(job_id, body)


@router.delete("/jobs/{job_id}", response_model=OkResponse)
def delete_job(job_id: str = Depends(require_id("job_id")),
               svc=Depends(get_services)) -> dict:
    svc.jobs.delete(job_id)
    return {"ok": True}


@router.post("/jobs", status_code=202, response_model=JobCreateResponse)
def create_jobs(body: JobCreateRequest, response: Response, svc=Depends(get_services)) -> dict:
    result, status_code = svc.jobs.create(body)  # create trả (data, 200|202)
    response.status_code = status_code
    return result