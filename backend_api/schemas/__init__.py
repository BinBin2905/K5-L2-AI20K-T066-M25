# Re-export schema. Router import từ đây.
from backend_api.schemas.compare import CompareResponse
from backend_api.schemas.health import HealthResponse
from backend_api.schemas.jobs import (
    JobCreateRequest,
    JobCreateResponse,
    JobDetailResponse,
    JobImagesResponse,
    JobListResponse,
    JobResultResponse,
    LogResponse,
    JobPatchRequest
)
from backend_api.schemas.models import ModelListResponse, ModelUploadResponse
from backend_api.schemas.uploads import (
    UploadCreateResponse,
    UploadDetailResponse,
    UploadFilesResponse,
    UploadListItem,
    UploadPairResponse,
)
from backend_api.schemas.common import OkResponse

__all__ = [
    "CompareResponse",
    "HealthResponse",
    "JobCreateRequest",
    "JobCreateResponse",
    "JobDetailResponse",
    "JobImagesResponse",
    "JobListResponse",
    "JobResultResponse",
    "LogResponse",
    "ModelListResponse",
    "ModelUploadResponse",
    "OkResponse",
    "UploadCreateResponse",
    "UploadDetailResponse",
    "UploadFilesResponse",
    "UploadListItem",
    "UploadPairResponse",
]
