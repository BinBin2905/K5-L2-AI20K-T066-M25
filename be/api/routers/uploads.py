from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.routing import APIRoute
from fastapi.responses import FileResponse

from api.core import validate_upload_id_param
from api.schemas import (
    UploadDetailResponse,
    UploadFilesResponse,
    UploadMeta,
    UploadPairResponse,
    UploadResponse,
)

class LargeFormRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def parse_large_multipart(request: Request):
            if request.headers.get("content-type", "").startswith("multipart/form-data"):
                await request.form(max_files=10000)
            return await handler(request)

        return parse_large_multipart


router = APIRouter(prefix="/uploads", tags=["uploads"], route_class=LargeFormRoute)


@router.post("/pair", response_model=UploadPairResponse)
async def upload_pair(
    request: Request,
    images: list[UploadFile] = File(...),
    gt: list[UploadFile] = File(...),
    name: str | None = Form(None),
):
    svc = request.app.state.upload_service
    return await svc.create_pair(images=images, gt=gt, name=name)


@router.post("", response_model=UploadResponse)
async def create_upload(
    request: Request,
    kind: Literal["images", "gt"] = Form(...),
    files: list[UploadFile] = File(...),
    name: str | None = Form(None),
    linked_upload_id: str | None = Form(None),
):
    svc = request.app.state.upload_service
    return await svc.create_upload(
        kind=kind,
        files=files,
        name=name,
        linked_upload_id=linked_upload_id,
    )


@router.get("", response_model=list[UploadMeta])
def list_uploads(
    request: Request,
    kind: Literal["images", "gt"] | None = Query(None),
    unlinked: bool | None = Query(None),
):
    svc = request.app.state.upload_service
    return svc.list_uploads(kind=kind, unlinked=unlinked)


@router.put("/{upload_id}", response_model=UploadResponse)
async def replace_upload(
    request: Request,
    upload_id: str = Depends(validate_upload_id_param),
    files: list[UploadFile] = File(...),
):
    svc = request.app.state.upload_service
    return await svc.replace_upload(upload_id=upload_id, files=files)


@router.delete("/{upload_id}")
def delete_upload(
    request: Request,
    upload_id: str = Depends(validate_upload_id_param),
    cascade: bool = Query(True),
):
    svc = request.app.state.upload_service
    return svc.delete_upload(upload_id=upload_id, cascade=cascade)


@router.get("/{upload_id}", response_model=UploadDetailResponse)
def get_upload_detail(
    request: Request,
    upload_id: str = Depends(validate_upload_id_param),
):
    svc = request.app.state.upload_service
    return svc.get_upload_detail(upload_id)


@router.get("/{upload_id}/files", response_model=UploadFilesResponse)
def list_upload_files(
    request: Request,
    upload_id: str = Depends(validate_upload_id_param),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    svc = request.app.state.upload_service
    return svc.list_upload_files(upload_id=upload_id, offset=offset, limit=limit)


@router.get("/{upload_id}/files/{file_path:path}")
def get_upload_file(
    request: Request,
    file_path: str,
    upload_id: str = Depends(validate_upload_id_param),
):
    svc = request.app.state.upload_service
    target = svc.get_upload_file_path(upload_id=upload_id, rel_path=file_path)
    return FileResponse(path=str(target))
