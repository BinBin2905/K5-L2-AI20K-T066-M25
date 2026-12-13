"""Job routes: queue, progress, result, artifacts and cancellation."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, Query, Response
from fastapi.responses import FileResponse

from backend_api.core import get_services, require_id
from backend_api.schemas import (
    JobCreateRequest, JobCreateResponse, JobDetailResponse, JobImagesResponse,
    JobListResponse, JobPatchRequest, JobResultResponse, LogResponse, OkResponse,
)

router = APIRouter()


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
    return svc.jobs.list_jobs(
        series_id, group_id, status, model,
        images_upload_id, gt_upload_id, offset, limit,
    )


@router.post("/jobs", status_code=202, response_model=JobCreateResponse)
def create_jobs(body: JobCreateRequest, response: Response, svc=Depends(get_services),
                x_image_key: str = Header("")) -> dict:
    result, status_code = svc.jobs.create(body, image_key=x_image_key)
    response.status_code = status_code
    return result


@router.get("/jobs/{job_id}", response_model=JobDetailResponse)
def get_job(job_id: str = Depends(require_id("job_id")), svc=Depends(get_services)) -> dict:
    return svc.jobs.get(job_id)


@router.get("/jobs/{job_id}/result", response_model=JobResultResponse)
def get_result(job_id: str = Depends(require_id("job_id")), svc=Depends(get_services)) -> dict:
    return svc.jobs.result(job_id)


@router.get("/jobs/{job_id}/logs", response_model=LogResponse)
def get_logs(
    job_id: str = Depends(require_id("job_id")),
    tail: int = Query(200, ge=1, le=5000),
    svc=Depends(get_services),
) -> dict:
    return svc.jobs.logs(job_id, tail)


@router.post("/jobs/{job_id}/cancel", response_model=OkResponse)
def cancel_job(job_id: str = Depends(require_id("job_id")), svc=Depends(get_services)) -> dict:
    return svc.jobs.cancel(job_id)


@router.get("/jobs/{job_id}/images", response_model=JobImagesResponse)
def list_images(
    job_id: str = Depends(require_id("job_id")),
    kind: str = Query("preview"),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    svc=Depends(get_services),
) -> dict:
    return svc.jobs.list_images(job_id, kind, offset, limit)


@router.post("/jobs/{job_id}/preview-compare", response_model=JobImagesResponse)
def preview_compare(job_id: str = Depends(require_id("job_id")), svc=Depends(get_services)) -> dict:
    return svc.preview.run(job_id)


@router.get("/jobs/{job_id}/files/{path:path}")
def job_file(
    path: str,
    job_id: str = Depends(require_id("job_id")),
    svc=Depends(get_services),
) -> FileResponse:
    return FileResponse(svc.jobs.resolve_file(job_id, path))


@router.patch("/jobs/{job_id}", response_model=JobDetailResponse)
def patch_job(
    job_id: str = Depends(require_id("job_id")),
    body: JobPatchRequest = ...,
    svc=Depends(get_services),
) -> dict:
    return svc.jobs.patch(job_id, body)


@router.delete("/jobs/{job_id}", response_model=OkResponse)
def delete_job(job_id: str = Depends(require_id("job_id")), svc=Depends(get_services)) -> dict:
    svc.jobs.delete(job_id)
    return {"ok": True}
