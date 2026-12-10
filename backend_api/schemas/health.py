# Response GET /health.
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    cuda_available: bool
    gpu_name: Optional[str] = None
    version: str
