import torch
from fastapi import APIRouter, Request

from api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    cuda_avail = torch.cuda.is_available()
    gpu_name = torch.cuda.get_device_name(0) if cuda_avail else None
    return HealthResponse(
        status="ok",
        cuda_available=cuda_avail,
        gpu_name=gpu_name,
        version=request.app.state.settings.version,
    )
