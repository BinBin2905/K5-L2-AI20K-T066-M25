# ErrorResponse và Warning dùng chung mọi router.
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class Warning(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: str
    message: str
    missing: Optional[list[str]] = None
    invalid: Optional[list[dict[str, Any]]] = None


class OkResponse(BaseModel):
    ok: bool = True


class NamedUrl(BaseModel):
    name: str
    url: str


class FileItem(NamedUrl):
    size_kb: float


class FilePage(BaseModel):
    total: int
    items: list[FileItem] = Field(default_factory=list)


class ImagePage(BaseModel):
    total: int
    items: list[NamedUrl] = Field(default_factory=list)
