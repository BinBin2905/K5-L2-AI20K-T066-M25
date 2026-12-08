from typing import Literal

from fastapi import APIRouter, Body, Depends, Query, Request, status
from fastapi.responses import FileResponse

from api.core import validate_job_id_param
from api.schemas import (
    JobCreateRequest,
    JobCreateResponse,
    JobDetailResponse,
    JobListItem,
    PreviewCompareRequest,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def create_jobs(request: Request, body: JobCreateRequest):
    svc = request.app.state.job_service
    return svc.create_jobs(body)


@router.get("", response_model=list[JobListItem])
def list_jobs(request: Request):
    svc = request.app.state.job_service
    return svc.list_jobs()


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
):
    svc = request.app.state.job_service
    return svc.get_job(job_id)


@router.post("/{job_id}/cancel")
def cancel_job(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
):
    svc = request.app.state.job_service
    return svc.cancel_job(job_id)


@router.get("/{job_id}/result")
def get_job_result(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
):
    svc = request.app.state.job_service
    return svc.get_job_result(job_id)


@router.get("/{job_id}/logs")
def get_job_logs(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
    tail: int = Query(200, ge=1, le=5000),
):
    svc = request.app.state.job_service
    return svc.get_job_logs(job_id, tail=tail)


@router.get("/{job_id}/images")
def get_job_images(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
    kind: Literal["preview", "prelabel", "compare"] = Query("preview"),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
):
    svc = request.app.state.job_service
    return svc.get_job_images(job_id, kind=kind, offset=offset, limit=limit)


@router.get("/{job_id}/files/{file_path:path}")
def get_job_file(
    request: Request,
    file_path: str,
    job_id: str = Depends(validate_job_id_param),
):
    svc = request.app.state.job_service
    target = svc.get_job_file_path(job_id, file_path)
    return FileResponse(path=str(target))


@router.post("/{job_id}/preview-compare")
def preview_compare(
    request: Request,
    job_id: str = Depends(validate_job_id_param),
    body: PreviewCompareRequest | None = Body(default=None),
):
    preview_svc = request.app.state.preview_service
    class_names = body.class_names if body else None
    return preview_svc.generate_preview_compare(job_id, class_names=class_names)
