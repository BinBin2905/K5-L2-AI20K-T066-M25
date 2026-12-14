from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ApiConnection(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    url: str = Field(min_length=1, max_length=2048)
    display_name: str = Field(default="", max_length=64, pattern=r"^[\w .()-]*$")


class ApiUpdate(ApiConnection):
    expected_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class ModelItem(BaseModel):
    name: str
    size_mb: float
    type: Literal["rtdetr", "yolo", "onnx", "predictions", "external"]
    sha256: Optional[str] = None
    size: Optional[int] = None
    uploaded_at: Optional[str] = None
    display_name: Optional[str] = None
    classes: Optional[dict[int, str]] = None
    api_url: str | None = None


class ModelListResponse(BaseModel):
    models: list[ModelItem] = Field(default_factory=list)


class ModelUploadResponse(ModelItem):
    pass
