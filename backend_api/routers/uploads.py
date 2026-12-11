# /uploads. POST /uploads/pair khai báo trước /uploads/{upload_id}.
from __future__ import annotations

import logging
from time import perf_counter
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.routing import APIRoute
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from backend_api.core import get_services, require_id
from backend_api.schemas import (
    OkResponse,
    UploadCreateResponse,
    UploadDetailResponse,
    UploadFilesResponse,
    UploadListItem,
    UploadPairResponse,
)
from backend_api.schemas.uploads import FromPathRequest

log = logging.getLogger(__name__)


class UploadRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request):
            if request.method in {"POST", "PUT"} and request.headers.get(
                "content-type", ""
            ).lower().startswith("multipart/form-data"):
                limit = get_services().uploads.settings.max_upload_files
                start = getattr(request.state, "started_at", perf_counter())
                max_files = limit * (2 if self.path == "/uploads/pair" else 1)
                async with request.form(max_files=max_files):
                    parsed = perf_counter()
                    response = await handler(request)
                elapsed = parsed - start
                log.log(logging.WARNING if elapsed >= 5 else logging.INFO,
                        "multipart path=%s bytes=%s recv_parse=%.3fs total=%.3fs",
                        self.path, request.headers.get("content-length", "?"),
                        elapsed, perf_counter() - start)
                return response
            return await handler(request)

        return handle


router = APIRouter(route_class=UploadRoute)


@router.post("/uploads/pair", response_model=UploadPairResponse)
async def create_pair(
    images: list[UploadFile] = File(...),
    gt: list[UploadFile] = File(...),
    name: Optional[str] = Form(None),
    ann_format: Optional[str] = Form(None),
    gt_geometry: Optional[str] = Form(None),
    svc=Depends(get_services),
) -> dict:
    return await run_in_threadpool(svc.uploads.save_pair, images, gt, name, ann_format, gt_geometry)


@router.post("/uploads", response_model=UploadCreateResponse)
async def create_upload(
    kind: str = Form(...),
    files: list[UploadFile] = File(...),
    name: Optional[str] = Form(None),
    linked_upload_id: Optional[str] = Form(None),
    ann_format: Optional[str] = Form(None),
    gt_geometry: Optional[str] = Form(None),
    svc=Depends(get_services),
) -> dict:
    return await run_in_threadpool(
        svc.uploads.save, kind, files, name, linked_upload_id, ann_format, gt_geometry
    )

@router.post("/uploads/from-path", response_model=UploadCreateResponse)
async def upload_from_path(body: FromPathRequest, svc=Depends(get_services)) -> dict:
    return await run_in_threadpool(
        svc.uploads.import_from_path,
        body.kind, body.path, body.name, body.linked_upload_id,
        body.ann_format, body.gt_geometry,
    )

@router.get("/uploads", response_model=list[UploadListItem])
def list_uploads(
    kind: Optional[str] = Query(None),
    unlinked: Optional[bool] = Query(None),
    svc=Depends(get_services),
) -> list:
    return svc.uploads.list_uploads(kind, unlinked)


@router.get("/uploads/{upload_id}", response_model=UploadDetailResponse)
def get_upload(upload_id: str = Depends(require_id("upload_id")), svc=Depends(get_services)) -> dict:
    return svc.uploads.detail(upload_id)


@router.get("/uploads/{upload_id}/files", response_model=UploadFilesResponse)
def list_upload_files(
    upload_id: str = Depends(require_id("upload_id")),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    svc=Depends(get_services),
) -> dict:
    return svc.uploads.list_files(upload_id, offset, limit)


@router.get("/uploads/{upload_id}/files/{path:path}")
def upload_file(
    path: str,
    upload_id: str = Depends(require_id("upload_id")),
    svc=Depends(get_services),
) -> FileResponse:
    return FileResponse(svc.uploads.resolve_file(upload_id, path))


@router.put("/uploads/{upload_id}", response_model=UploadCreateResponse)
async def replace_upload(
    upload_id: str = Depends(require_id("upload_id")),
    files: list[UploadFile] = File(...),
    ann_format: Optional[str] = Form(None),
    gt_geometry: Optional[str] = Form(None),
    svc=Depends(get_services),
) -> dict:
    return await run_in_threadpool(svc.uploads.replace, upload_id, files, ann_format, gt_geometry)


@router.delete("/uploads/{upload_id}", response_model=OkResponse)
def delete_upload(
    upload_id: str = Depends(require_id("upload_id")),
    cascade: bool = Query(True),
    svc=Depends(get_services),
) -> dict:
    svc.uploads.delete(upload_id, cascade)
    return {"ok": True}


