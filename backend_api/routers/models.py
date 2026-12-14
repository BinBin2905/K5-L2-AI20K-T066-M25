# /models: list, upload checkpoint hoặc ZIP, xóa. I/O nặng chạy trong threadpool.
from __future__ import annotations
import logging
from time import perf_counter
from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, Form, Request
from starlette.concurrency import run_in_threadpool

from backend_api.core import get_services, ApiError
from backend_api.services import image_manager_client as images
from backend_api.schemas.jobs import Framework
from backend_api.schemas.models import ApiConnection, ApiUpdate
from backend_api.services.sandbox_client import sandbox
from backend_api.schemas import ModelListResponse, ModelUploadResponse, OkResponse

router = APIRouter()
log = logging.getLogger(__name__)


@router.get("/models", response_model=ModelListResponse)
def list_models(svc=Depends(get_services)) -> dict:
    result = svc.models.list_models()
    if images.enabled():
        try:
            rows = images.manager("GET", "/images")
        except ApiError:
            log.warning("Image Manager offline")
        else:
            result["models"].extend(images.model(row) for row in rows if row["state"] == "ready")
    return result


@router.get("/models/access")
def access():
    return {"demo": images.demo_mode()}


@router.post("/models/connect-api", status_code=201)
def connect_api(body: ApiConnection, svc=Depends(get_services)):
    return svc.models.connect_api(**body.model_dump())


@router.put("/models/{name}/api")
def update_api(name: str, body: ApiUpdate, svc=Depends(get_services)):
    return svc.models.connect_api(name=name, **body.model_dump())


@router.post("/models", status_code=201, response_model=ModelUploadResponse)
async def upload_model(
    request: Request,
    file: UploadFile = File(...),
    display_name: Optional[str] = Form(None),
    svc=Depends(get_services),
) -> dict:
    parsed = perf_counter()
    start = getattr(request.state, "started_at", parsed)
    model = await run_in_threadpool(svc.models.save, file, display_name)
    elapsed = parsed - start
    log.log(logging.WARNING if elapsed >= 5 else logging.INFO,
            "multipart kind=model name=%s bytes=%s recv_parse=%.3fs total=%.3fs",
            model["name"], file.size, elapsed, perf_counter() - start)
    return model


@router.delete("/models/{name}", response_model=OkResponse)
def delete_model(name: str, svc=Depends(get_services)) -> dict:
    return svc.models.delete(name)


@router.get("/models/{name}/classes")
def model_classes(name: str, framework: Framework = "ultralytics", svc=Depends(get_services)) -> dict[int, str]:
    if images.managed(name) and framework == "external":
        return images.metadata(name)["classes"]
    return sandbox.names(framework, svc.models.resolve(name))


@router.get("/runners")
def list_runners():
    return sandbox.profiles()


@router.post("/models/{name}/mapping")
def suggest_mapping(name: str, gt_id: str, framework: Framework, classes: list[str | int],
                    svc=Depends(get_services)):
    gt = svc.uploads.require_kind(gt_id, "gt")
    labels = gt.get("classes") or []
    names = model_classes(name, framework, svc)
    rows = sandbox.mapping(labels, names, classes)
    return {"names": names, "rows": rows, "revision": gt.get("revision")}
