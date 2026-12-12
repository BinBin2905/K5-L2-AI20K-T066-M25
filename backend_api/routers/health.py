from __future__ import annotations

from fastapi import APIRouter

from backend_api.core import settings
from backend_api.services.sandbox_client import sandbox
from backend_api.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> dict:
    return {"status": "ok", "version": settings.version, **sandbox.request("/health", timeout=5)}
