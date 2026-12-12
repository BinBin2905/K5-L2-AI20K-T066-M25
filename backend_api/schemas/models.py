from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ModelItem(BaseModel):
    name: str
    size_mb: float
    type: Literal["rtdetr", "yolo", "onnx", "predictions", "external"]
    sha256: Optional[str] = None
    size: Optional[int] = None
    uploaded_at: Optional[str] = None
    display_name: Optional[str] = None
    classes: Optional[dict[int, str]] = None


class ModelListResponse(BaseModel):
    models: list[ModelItem] = Field(default_factory=list)


class ModelUploadResponse(ModelItem):
    pass