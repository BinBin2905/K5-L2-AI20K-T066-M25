# App: CORS, middleware, exception handlers, khởi tạo service, include_router.
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend_api.core import ApiError, set_services, settings
from backend_api.events import UploadEventsMiddleware
from backend_api.logging_conf import RequestLoggingMiddleware, setup_logging
from backend_api.routers import compare, events, health, images, jobs, logs, models, series, uploads
from backend_api.services.compare_service import CompareService
from backend_api.services.job_service import JobService
from backend_api.services.model_service import ModelService
from backend_api.services.preview_service import PreviewService
from backend_api.services.upload_service import UploadService
from backend_api.services.series_service import SeriesService

setup_logging(settings.workspace)
logger = logging.getLogger(__name__)


class Services:
    def __init__(self) -> None:
        self.uploads = UploadService(settings)
        self.models = ModelService(settings)
        self.jobs = JobService(settings, self.uploads.require_kind, self.models.resolve,
                               models_meta=self.models.get_meta)
        self.series = SeriesService(settings, self.uploads.require_kind, self.jobs)
        self.jobs.bind_series(self.series)
        self.uploads.bind_jobs(self.jobs.reserve_uploads, self.jobs.release_uploads)
        self.models.bind_jobs(self.jobs.jobs_using_model, self.jobs._lock)
        self.compare = CompareService(self.jobs, self.series)
        self.preview = PreviewService(settings, self.jobs)


set_services(Services())

app = FastAPI(title="M25 Prelabel Bench", version=settings.version)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(UploadEventsMiddleware)


@app.exception_handler(ApiError)
async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=exc.payload)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    missing: list[str] = []
    invalid: list[dict] = []
    for err in exc.errors():
        loc = [str(item) for item in err.get("loc", []) if item not in ("body", "query")]
        field = ".".join(loc) if loc else "body"
        reason = err.get("msg", "invalid")
        for prefix in ("Value error, ", "Assertion failed, "):
            if reason.startswith(prefix):
                reason = reason[len(prefix) :]
        if err.get("type") == "missing":
            missing.append(field)
        else:
            invalid.append({"field": field, "reason": reason})
    parts = []
    if missing:
        parts.append("Thiếu tham số bắt buộc: " + ", ".join(missing))
    if invalid:
        parts.append("Tham số không hợp lệ")
    return JSONResponse(
        status_code=422,
        content={
            "error": "invalid_params",
            "missing": missing,
            "invalid": invalid,
            "message": "; ".join(parts) or "Validation error",
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "http_error", "message": str(exc.detail)},
    )


@app.exception_handler(Exception)
async def unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled: %s", exc)
    return JSONResponse(status_code=500, content={"error": "internal_error", "message": "Lỗi server"})


app.include_router(health.router)
app.include_router(models.router)
app.include_router(images.router)
app.include_router(uploads.router)
app.include_router(jobs.router)
app.include_router(compare.router)
app.include_router(series.router)
app.include_router(logs.router)
app.include_router(events.router)
