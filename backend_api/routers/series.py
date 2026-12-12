from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, model_validator
from backend_api.schemas.jobs import validate_thresholds
from backend_api.core import get_services, require_id

router = APIRouter(prefix="/series", tags=["series"])

class SeriesCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    images_upload_id: str
    gt_upload_id: str
    classes: Optional[list] = None
    skip_missing_gt: bool = True
    conf_threshold: float = 0.25
    eval_conf: float = 0.001
    iou_threshold: float = 0.7
    correction_iou: float = 0.5
    device: str = "cuda"

    @model_validator(mode="after")
    def thresholds(self):
        validate_thresholds(self.eval_conf, self.conf_threshold)
        return self


class SeriesPatchRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

@router.post("", status_code=201)
def create_series(body: SeriesCreateRequest, svc=Depends(get_services)) -> dict:
    return svc.series.create(body.model_dump())

@router.get("")
def list_series(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                svc=Depends(get_services)) -> dict:
    return svc.series.list(offset, limit)

@router.get("/{series_id}")
def get_series(series_id: str = Depends(require_id("series_id")),
               svc=Depends(get_services)) -> dict:
    return svc.series.public(svc.series.get(series_id))

@router.patch("/{series_id}")
def patch_series(series_id: str = Depends(require_id("series_id")),
                 body: SeriesPatchRequest = ...,
                 svc=Depends(get_services)) -> dict:
    return svc.series.update(series_id, body.name, body.description)

@router.delete("/{series_id}")
def delete_series(series_id: str = Depends(require_id("series_id")),
                  delete_jobs: bool = Query(False),
                  svc=Depends(get_services)) -> dict:
    svc.series.delete(series_id, delete_jobs)
    return {"ok": True}