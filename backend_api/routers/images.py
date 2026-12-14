"""One local submitter and one independent reviewer. No endpoint for arbitrary execution."""
import re
from typing import Literal

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from backend_api.core import ApiError, get_services
from backend_api.services.image_manager_client import authorize, demo_mode, enabled, manager

router = APIRouter(prefix="/image-submissions")


class Version(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=64)
    version: str = Field(min_length=1, max_length=32)


class RegistryImage(Version):
    reference: str = Field(min_length=1, max_length=255)


def image_path(uid):
    if not re.fullmatch("[a-f0-9]{16}", uid):
        raise ApiError(404, "unknown_image", "ID không hợp lệ")
    return "/images/" + uid


@router.get("/availability")
def availability():
    result = {"mode": manager("GET", "/health")["mode"] if enabled() else "disabled"}
    if demo_mode():
        result["demo"] = True
    return result


@router.get("")
def submissions(x_image_key: str = Header("")):
    role = authorize(x_image_key)
    return {"role": role, "items": manager("GET", "/images")}


def check_registry(body: Version):
    if isinstance(body, RegistryImage) and body.reference.startswith("127.0.0.1:") and not demo_mode():
        raise ApiError(403, "demo_only", "Registry local chỉ dành cho demo.")


@router.post("/registry", status_code=202)
def registry(body: RegistryImage, x_image_key: str = Header("")):
    authorize(x_image_key, "submit")
    check_registry(body)
    return manager("POST", "/registry", json=body.model_dump())


@router.put("/{uid}", status_code=202)
def update(uid: str, body: RegistryImage | Version, x_image_key: str = Header("")):
    role = authorize(x_image_key, "submit")
    check_registry(body)
    image_path(uid)
    return get_services().jobs.change_image(uid, body.model_dump(), demo=role == "demo")


@router.delete("/{uid}")
def remove(uid: str, x_image_key: str = Header("")):
    authorize(x_image_key, "review")
    image_path(uid)
    return get_services().jobs.change_image(uid)


@router.post("/fixtures", status_code=202)
def fixture(body: Version, x_image_key: str = Header("")):
    authorize(x_image_key, "submit")
    return manager("POST", "/fixtures", json=body.model_dump())


@router.post("", status_code=202)
async def archive(request: Request, name: str, version: str, x_image_key: str = Header("")):
    authorize(x_image_key, "submit")
    if request.headers.get("content-type") != "application/x-tar":
        raise ApiError(415, "invalid_type", "Chỉ nhận TAR không nén")
    limit = 16 * 1024**2
    if not request.headers.get("content-length", "").isdigit() or not 0 < int(request.headers["content-length"]) <= limit:
        raise ApiError(413, "invalid_size", "TAR cần có dữ liệu và tối đa 16 MiB")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise ApiError(413, "invalid_size", "TAR tối đa 16 MiB")
        body.extend(chunk)
    return await run_in_threadpool(manager, "POST", "/archives", params={"name": name, "version": version},
                                   content=bytes(body))


@router.get("/{uid}")
@router.get("/{uid}/report")
def status(uid: str, x_image_key: str = Header("")):
    authorize(x_image_key)
    return manager("GET", image_path(uid))


@router.post("/{uid}/{action}")
def decision(uid: str, action: Literal["approve", "reject", "revoke"], digest: str = "", x_image_key: str = Header("")):
    authorize(x_image_key, "review")
    result = manager("POST", image_path(uid) + "/" + action, params={"digest": digest})
    if action == "revoke":
        jobs = get_services().jobs
        for job in jobs.jobs_using_model(f"managed-{uid}.api"):
            try:
                jobs.cancel(job)
            except ApiError as exc:
                if exc.status != 409:
                    raise
    return result
