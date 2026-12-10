from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field
from backend_api.schemas.common import FilePage

class UploadListItem(BaseModel):
    upload_id: str
    kind: str
    name: str = ""
    created_at: str
    num_files: int
    total_mb: float
    linked_upload_id: Optional[str] = None
    ann_format: Optional[str] = None
    converted: Optional[bool] = None
    content_hash: Optional[str] = None
    revision: int = 1

class UploadDetailResponse(UploadListItem):
    classes: Optional[list[str]] = None
    sample_files: list[str] = Field(default_factory=list)

class UploadCreateResponse(UploadDetailResponse):
    skipped: int = 0
    notice: Optional[str] = None

class UploadPairResponse(BaseModel):
    images: UploadCreateResponse
    gt: UploadCreateResponse

class UploadFilesResponse(FilePage):
    pass

class FromPathRequest(BaseModel):
    kind: str
    path: str
    name: Optional[str] = None
    linked_upload_id: Optional[str] = None
    ann_format: Optional[str] = None
    gt_geometry: Optional[str] = None