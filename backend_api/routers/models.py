# /models: list, upload một file .pt, xóa. I/O nặng chạy trong threadpool.
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, Form
from starlette.concurrency import run_in_threadpool

from backend_api.core import get_services
from backend_api.schemas import ModelListResponse, ModelUploadResponse, OkResponse

router = APIRouter()


@router.get("/models", response_model=ModelListResponse)
def list_models(svc=Depends(get_services)) -> dict:
    return svc.models.list_models()


@router.post("/models", status_code=201, response_model=ModelUploadResponse)
async def upload_model(
    file: UploadFile = File(...),
    display_name: Optional[str] = Form(None),
    svc=Depends(get_services),
) -> dict:
    return await run_in_threadpool(svc.models.save, file, display_name) 


@router.delete("/models/{name}", response_model=OkResponse)
def delete_model(name: str, svc=Depends(get_services)) -> dict:
    return svc.models.delete(name)
