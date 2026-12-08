from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.core import ApiError, Settings
from api.logging_conf import RequestLoggingMiddleware, setup_logging
from api.routers import compare, health, jobs, models, uploads
from api.services.compare_service import CompareService
from api.services.job_service import JobService
from api.services.preview_service import PreviewService
from api.services.upload_service import UploadService


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    cfg.ensure_dirs()
    logger = setup_logging(cfg.log_file)

    app = FastAPI(title="PreLabel Eval API", version=cfg.version)
    app.state.settings = cfg
    app.state.logger = logger

    upload_service = UploadService(cfg, logger)
    job_service = JobService(cfg, logger, upload_service)
    upload_service.set_jobs_using_cb(job_service.jobs_using)
    preview_service = PreviewService(cfg, logger, job_service, upload_service)
    compare_service = CompareService(job_service)

    app.state.upload_service = upload_service
    app.state.job_service = job_service
    app.state.preview_service = preview_service
    app.state.compare_service = compare_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:8501",
            "http://127.0.0.1:8501",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware, logger=logger)

    @app.exception_handler(ApiError)
    async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_dict())

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": f"http_{exc.status_code}", "message": str(exc.detail)},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        missing: list[str] = []
        invalid: list[dict[str, str]] = []
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
            field = ".".join(loc) if loc else "body"
            err_type = err.get("type", "")
            if err_type == "missing":
                missing.append(field)
            else:
                invalid.append({"field": field, "reason": err.get("msg", "Giá trị không hợp lệ")})

        parts: list[str] = []
        if missing:
            parts.append(f"Thiếu tham số bắt buộc: {', '.join(missing)}")
        if invalid:
            parts.append(f"Tham số không hợp lệ: {', '.join(i['field'] for i in invalid)}")
        message = "; ".join(parts) or "Tham số không hợp lệ"

        return JSONResponse(
            status_code=422,
            content={
                "error": "invalid_params",
                "missing": missing,
                "invalid": invalid,
                "message": message,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "message": "Lỗi server"},
        )

    app.include_router(health.router)
    app.include_router(models.router)
    app.include_router(uploads.router)
    app.include_router(jobs.router)
    app.include_router(compare.router)

    return app


app = create_app()
