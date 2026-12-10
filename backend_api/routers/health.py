# GET /health — đọc cache khởi động, không thăm GPU mỗi request.
from __future__ import annotations

from fastapi import APIRouter

from backend_api.core import settings
from backend_api.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> dict:
    return settings.health
