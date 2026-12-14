"""Internal client for the trusted fixture manager."""
import os
import re
import secrets
import time
from contextlib import contextmanager

import httpx

from backend_api.core import ApiError


def enabled():
    return os.getenv("M25_IMAGE_SIMULATION") == "1"


def demo_mode():
    return os.getenv("M25_DEMO_MODE") == "1"


def authorize(token, role=None):
    if not enabled():
        raise ApiError(403, "simulation_disabled", "Chưa bật mô phỏng Docker Images")
    if demo_mode() and not token:
        return "demo"
    keys = {k: os.getenv(f"M25_{k.upper()}_KEY", "") for k in ("submit", "review", "manager")}
    if len(set(keys.values())) != 3 or any(len(k) < 32 for k in keys.values()):
        raise ApiError(503, "simulation_config", "Cần ba khóa riêng, mỗi khóa ít nhất 32 ký tự")
    for who in ("submit", "review"):
        if role in (None, who) and secrets.compare_digest(token.encode(), keys[who].encode()):
            return who
    raise ApiError(403, "unauthorized", "Khóa không hợp lệ hoặc thiếu quyền")


def manager(method, path, **kwargs):
    if not enabled():
        raise ApiError(403, "simulation_disabled", "Mô phỏng chưa bật")
    host = os.getenv("M25_MANAGER_HOST", "127.0.0.1")
    if host not in ("127.0.0.1", "sandbox"):
        raise ApiError(503, "manager_config", "Invalid manager host")
    port = int(os.getenv("M25_MANAGER_PORT", "9010"))
    try:
        response = httpx.request(method, f"http://{host}:{port}{path}", trust_env=False,
                                 headers={"X-Manager-Key": os.getenv("M25_MANAGER_KEY", "")},
                                 timeout=httpx.Timeout(30, connect=2), **kwargs)
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ApiError(503, "manager_unavailable", "Không kết nối được Image Manager") from exc
    if not response.is_success:
        detail = data.get("detail")
        raise ApiError(response.status_code, "manager_error", detail if isinstance(detail, str) else "Thông tin không hợp lệ")
    return data


def managed(name):
    return enabled() and re.fullmatch(r"managed-[a-f0-9]{16}\.api", name or "") is not None


def model(row):
    if not row["fixture"] or row["state"] != "ready":
        raise ApiError(409, "image_unavailable", "Mẫu chưa được duyệt hoặc đã thu hồi")
    mode = "Docker" if row.get("docker") else "mô phỏng"
    return {"name": f"managed-{row['id']}.api", "display_name": f"{row['name']} · {row['version']} ({mode})",
            "type": "external", "size_mb": 0, "sha256": row["digest"], "image_id": row["id"],
            "classes": {int(k): v for k, v in row["classes"].items()}}


def metadata(name):
    return model(manager("GET", "/images/" + name[8:-4]))


@contextmanager
def runtime(job, cancel, update):
    meta = job["model_meta"]
    path = "/runtimes/" + job["job_id"]
    outcome = "failed"
    next_poll = time.monotonic() + 10

    def heartbeat():
        nonlocal next_poll
        if time.monotonic() >= next_poll:
            manager("POST", path + "/heartbeat")
            next_poll = time.monotonic() + 10

    update("provisioning")
    try:
        manager("POST", path, json={"image_id": meta["image_id"], "digest": meta["sha256"]})
        update("running")
        yield heartbeat
        outcome = "completed"
    finally:
        try:
            try:
                update("releasing")
            finally:
                manager("DELETE", path, params={"reason": "cancelled" if cancel.is_set() else outcome})
        except ApiError:
            update("cleanup_failed")
            raise
        update("released")
