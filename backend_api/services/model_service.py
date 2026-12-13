# ModelService: list, upload checkpoint hoặc ZIP, delete, resolve đường dẫn hoặc tên ultralytics.
from __future__ import annotations

import logging
import re
import tempfile
from functools import lru_cache
import os
import threading
from pathlib import Path
from time import perf_counter
from typing import Callable, Optional
import hashlib
from fastapi import UploadFile

from backend_api.services.sandbox_client import sandbox
from backend_api.core import (
    MODEL_NAME_RE,
    ApiError,
    Settings,
    stream_to_disk,now_iso, read_json, write_json
)


log = logging.getLogger(__name__)

_SIZES = ("n", "s", "m", "l", "x")
KNOWN_ULTRALYTICS = (
    {f"yolov8{size}.pt" for size in _SIZES}
    | {f"yolo11{size}.pt" for size in _SIZES}
    | {f"yolo12{size}.pt" for size in _SIZES}
    | {f"yolo26{size}.pt" for size in _SIZES}
    | {"rtdetr-l.pt", "rtdetr-x.pt"}
)
ALLOW_ANY_MODEL = os.environ.get("ALLOW_ANY_MODEL", "0") == "1"


def model_type(name: str) -> str:
    if name.endswith(".zip"):
        return "predictions"
    if name.endswith(".api"):
        return "external"
    if name.endswith(".onnx"):
        return "onnx"
    return "rtdetr" if "rtdetr" in name.lower() else "yolo"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=32)
def checkpoint_hash(path, version):
    return _sha256_file(path)


def file_version(path):
    file = Path(path)
    if not file.is_file():
        return None
    stat = file.stat()
    return stat.st_mtime_ns, stat.st_size, stat.st_ino


class ModelService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.models_dir = settings.models_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._job_lock = threading.RLock()
        self.jobs_using: Callable[[str], list[str]] = lambda _name: []

    def bind_jobs(self, jobs_using: Callable[[str], list[str]], lock=None) -> None:
        self._job_lock = lock or threading.RLock()
        self.jobs_using = jobs_using

    def _sidecar_path(self, name: str) -> Path:
        if not name.endswith(".pt"):
            return self.models_dir / ".metadata" / (name + ".json")
        return self.models_dir / f"{Path(name).stem}.json"

    def _read_sidecar(self, name: str) -> Optional[dict]:
        data = read_json(self._sidecar_path(name))
        return data if isinstance(data, dict) else None

    def list_models(self) -> dict:
        rows = []
        for path in sorted(self.models_dir.glob("*")):
            if path.name.startswith(".probe-") or not path.is_file() or not MODEL_NAME_RE.fullmatch(path.name):
                continue
            side = self._read_sidecar(path.name) or {}
            rows.append({
                "name": path.name,
                "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
                "type": side.get("type") or model_type(path.name),
                "sha256": checkpoint_hash(path, file_version(path)),
                "size": path.stat().st_size,
                "uploaded_at": side.get("uploaded_at"),
                "display_name": side.get("display_name") or path.stem,
                "classes": side.get("classes"),
            })
        return {"models": rows}

    def connect_api(self, url: str) -> dict:
        # Only operator-defined names and exact endpoints can reach the worker.
        for entry in os.getenv("M25_APPROVED_APIS", "").split():
            name, _, endpoint = entry.partition("=")
            if (re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}", name)
                    and not name.lower().startswith("managed-") and endpoint
                    and endpoint == url.strip().rstrip("/")):
                break
        else:
            raise ApiError(403, "api_not_approved", "URL chưa được phép. Gửi URL gốc cho quản trị viên để duyệt.")
        target = self.models_dir / f"{name}.api"
        if target.exists():
            raise ApiError(409, "model_exists", f"{name} đã có trong thư viện. Hãy kiểm tra kết nối bên dưới.")
        probe = tempfile.NamedTemporaryFile(dir=self.models_dir, prefix=".probe-", suffix=".api", delete=False)
        try:
            with probe:
                probe.write(endpoint.encode())
            classes = sandbox.names("external", probe.name)
            with self._lock:
                if target.exists():
                    raise ApiError(409, "model_exists", "API đã có trong thư viện.")
                Path(probe.name).replace(target)
        finally:
            Path(probe.name).unlink(missing_ok=True)
        return {"name": target.name, "classes": classes}

    def save(self, upload: UploadFile, display_name: Optional[str] = None) -> dict:
        raw = upload.filename or ""
        name = Path(raw).name
        if raw != name or not MODEL_NAME_RE.fullmatch(name) or name.endswith(".api"):
            raise ApiError(422, "invalid_params", "Tên file model không hợp lệ",
                           missing=[], invalid=[{"field": "file",
                           "reason": "tên phải khớp ^[\\w.\\-]+\\.(pt|onnx|zip)$"}])
        dest = self.models_dir / name
        tmp = self.models_dir / f".{name}.uploading"
        start = perf_counter()
        with self._lock:
            if dest.exists():
                raise ApiError(409, "model_exists",
                    f"Model {name} đã tồn tại. Đổi tên file (ví dụ thêm hậu tố) rồi tải lại.")
            try:
                limit = self.settings.max_model_bytes
                if name.endswith(".zip"):
                    limit = min(limit, 32 * 1024**2)
                stream_to_disk(upload, tmp, limit)
                if name.endswith(".zip"):
                    sandbox.request(f"/predictions/{name}/validate", {}, timeout=60)
                os.replace(tmp, dest)
                written = perf_counter()
            except Exception:
                tmp.unlink(missing_ok=True)
                raise
            side = {
                "sha256": checkpoint_hash(dest, file_version(dest)),
                "size": dest.stat().st_size,
                "type": model_type(name),
                "uploaded_at": now_iso(),
                "display_name": (display_name or Path(name).stem).strip() or Path(name).stem,
            }
            hashed = perf_counter()
            write_json(self._sidecar_path(name), side)
        end = perf_counter()
        stages = (written - start, hashed - written, end - hashed)
        log.log(logging.WARNING if max(stages) >= 5 else logging.INFO,
                "upload kind=model name=%s bytes=%s write=%.3fs hash=%.3fs meta=%.3fs total_service=%.3fs",
                name, side["size"], *stages, end - start)
        return {
            "name": name, "size_mb": round(side["size"] / (1024 * 1024), 2),
            "type": side["type"], "sha256": side["sha256"], "size": side["size"],
            "uploaded_at": side["uploaded_at"], "display_name": side["display_name"],
            "classes": side.get("classes"),
        }

    def delete(self, name: str) -> dict:
        if name.endswith(".api"):
            raise ApiError(403, "managed_endpoint", "API do quản trị viên quản lý")
        if not MODEL_NAME_RE.fullmatch(name):
            raise ApiError(404, "not_found", f"Model {name} không tồn tại")
        dest = (self.models_dir / name).resolve()
        root = self.models_dir.resolve()
        if not dest.is_relative_to(root):
            raise ApiError(404, "not_found", f"Model {name} không tồn tại")
        with self._lock, self._job_lock:
            busy = self.jobs_using(name)
            if busy:
                raise ApiError(
                    409, "model_in_use", "Model đang được job sử dụng", job_ids=busy
                )
            if not dest.is_file():
                raise ApiError(404, "not_found", f"Model {name} không tồn tại")
            dest.unlink()
            self._sidecar_path(name).unlink(missing_ok=True)
            for sidecar in (self.models_dir / ".metadata").glob(f"{name}.*.classes.json"):
                sidecar.unlink(missing_ok=True)
        log.info("Model deleted name=%s", name)
        return {"ok": True}

    def get_meta(self, name: str) -> dict:
        """Trả metadata công khai cho 1 model (dùng trong snapshot job)."""
        local = Path(self.resolve(name))
        if local.is_file():
            side = self._read_sidecar(name) or {}
            return {
                "name": name,
                "display_name": side.get("display_name") or Path(name).stem,
                "type": side.get("type") or model_type(name),
                "sha256": checkpoint_hash(local, file_version(local)),
                "size": local.stat().st_size,
            }
        return {"name": name, "display_name": Path(name).stem,
                "type": model_type(name), "sha256": None, "size": None}
    
    def resolve(self, name: str) -> str:
        if not MODEL_NAME_RE.fullmatch(name):
            raise ApiError(
                422,
                "invalid_params",
                "Tên model không hợp lệ",
                missing=[],
                invalid=[{"field": "models", "reason": "chọn file .pt, .onnx, .zip hoặc API đã cấu hình"}],
            )
        local = self.models_dir / name
        if local.is_file():
            return str(local.resolve())
        if name.endswith(".pt") and (ALLOW_ANY_MODEL or name in KNOWN_ULTRALYTICS):
            return name
        available = sorted(path.name for path in self.models_dir.glob("*") if MODEL_NAME_RE.fullmatch(path.name))
        raise ApiError(
            400,
            "model_not_found",
            f"Model '{name}' không có trong workspace/models và không nằm trong whitelist",
            available=available,
        )
