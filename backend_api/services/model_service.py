"""Workspace models, approved HTTP connections and job snapshots."""
from __future__ import annotations

import hashlib
import logging
import os
import re
import secrets
import tempfile
import threading
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from typing import Callable, Optional
from urllib.parse import urlsplit

from fastapi import UploadFile

from backend_api.core import ApiError, MODEL_NAME_RE, Settings, now_iso, read_json, stream_to_disk, write_json
from backend_api.services.image_manager_client import demo_mode
from backend_api.services.sandbox_client import sandbox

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


def api_target(url: str) -> tuple[str, str]:
    endpoint = url.strip().rstrip("/")
    try:
        parsed = urlsplit(endpoint)
        if (not parsed.hostname or parsed.username is not None or parsed.port == 0
                or any(c in endpoint for c in "\\?#") or any(c.isspace() or not c.isprintable() for c in endpoint)
                or not (parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "::1")))):
            raise ValueError
    except ValueError:
        raise ApiError(422, "invalid_endpoint", "Dùng HTTPS hoặc HTTP loopback, bỏ thông tin đăng nhập, query và fragment.") from None
    for entry in os.getenv("M25_APPROVED_APIS", "").split():
        alias, _, approved = entry.partition("=")
        if (approved == endpoint and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}", alias)
                and not alias.lower().startswith("managed-")):
            return alias, endpoint
    if not demo_mode():
        raise ApiError(403, "api_not_approved", "URL chưa được phép. Gửi URL gốc cho quản trị viên để duyệt.")
    if parsed.scheme != "https" or parsed.port not in (None, 443):
        raise ApiError(422, "invalid_endpoint", "Demo chỉ nhận HTTPS công khai cổng 443 hoặc URL đã duyệt.")
    label = re.sub("[^a-z0-9-]", "-", parsed.hostname)[:38]
    return f"api-{label}-{hashlib.sha256(endpoint.encode()).hexdigest()[:12]}", "public+" + endpoint


@lru_cache(maxsize=32)
def checkpoint_hash(path, version):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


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

    def _api_url(self, path: Path, side: dict) -> str | None:
        if (path.suffix != ".api" or path.name.lower().startswith(("managed-", ".probe-"))
                or path.is_symlink() or not path.is_file() or path.stat().st_size > 8192):
            return None
        try:
            raw = path.read_bytes()
            url = raw.decode().removeprefix("public+")
            alias, endpoint = api_target(url)
        except (UnicodeError, ApiError):
            return None
        # ponytail: old registrations have no provenance. Only the local demo can adopt an exact alias.
        legacy = not side and demo_mode() and path.stem == alias
        if raw == endpoint.encode() and (legacy or side.get("sha256") == hashlib.sha256(raw).hexdigest()):
            return url
        return None

    @staticmethod
    def _metadata(path: Path, side: dict) -> dict:
        version = file_version(path)
        return {
            "name": path.name,
            "display_name": side.get("display_name") or path.stem,
            "type": side.get("type") or model_type(path.name),
            "sha256": checkpoint_hash(path, version) if version else None,
            "size": version[1] if version else None,
        }

    def list_models(self) -> dict:
        rows = []
        for path in sorted(self.models_dir.glob("*")):
            if path.name.startswith(".probe-") or not MODEL_NAME_RE.fullmatch(path.name):
                continue
            # Keep the URL shown for consent and its hash in the same revision.
            with self._lock:
                if not path.is_file():
                    continue
                side = self._read_sidecar(path.name) or {}
                meta = self._metadata(path, side)
                rows.append({**meta, "size_mb": round(meta["size"] / 1024**2, 2),
                             "uploaded_at": side.get("uploaded_at"), "classes": side.get("classes"),
                             "api_url": self._api_url(path, side)})
        return {"models": rows}

    def _require_idle(self, name: str) -> None:
        busy = self.jobs_using(name)
        if busy:
            raise ApiError(409, "model_in_use", "Model đang được job sử dụng", job_ids=busy)

    def _require_api(self, name: str) -> Path:
        path = self.models_dir / name
        if (not MODEL_NAME_RE.fullmatch(name) or path.resolve().name != name
                or not self._api_url(path, self._read_sidecar(name) or {})):
            raise ApiError(403, "managed_endpoint", "Chỉ sửa hoặc xóa API đăng ký trên web còn được phép.")
        return path

    def connect_api(self, url: str, display_name="", *, name=None, expected_sha256=None) -> dict:
        alias, endpoint = api_target(url)
        raw = endpoint.encode()
        with self._lock:
            target = self._require_api(name) if name else self.models_dir / f"{alias}.api"
            if name:
                self._require_idle(name)
            elif target.exists():
                if self._api_url(target, self._read_sidecar(target.name) or {}) in (None, endpoint.removeprefix("public+")):
                    raise ApiError(409, "model_exists", "Tên hoặc URL này đã được đăng ký.")
                # The original alias may still belong to an edited connection.
                target = self.models_dir / f"{alias}-{secrets.token_hex(4)}.api"
        with tempfile.NamedTemporaryFile(dir=self.models_dir, prefix=".probe-", suffix=".api", delete_on_close=False) as probe:
            probe.write(raw)
            probe.close()
            classes = sandbox.names("external", probe.name)
            with self._lock, self._job_lock:
                if name:
                    self._require_api(name)
                    self._require_idle(name)
                    if checkpoint_hash(target, file_version(target)) != expected_sha256:
                        raise ApiError(409, "model_changed", "API đã đổi. Tải lại danh sách trước khi sửa.")
                elif target.exists():
                    raise ApiError(409, "model_exists", "Tên API đã có trong thư viện.")
                url_bytes = raw.removeprefix(b"public+")
                for other in self.models_dir.glob("*.api"):
                    if (other != target and not other.name.startswith(".probe-") and other.is_file()
                            and not other.is_symlink() and other.stat().st_size <= 8192
                            and other.read_bytes().strip().rstrip(b"/").removeprefix(b"public+") == url_bytes):
                        raise ApiError(409, "model_exists", "URL này đã được đăng ký.")
                sidecar = self._sidecar_path(target.name)
                previous = self._read_sidecar(target.name)
                write_json(sidecar, {"display_name": display_name or alias, "uploaded_at": now_iso(),
                                     "sha256": hashlib.sha256(raw).hexdigest()})
                try:
                    Path(probe.name).replace(target)
                except OSError:
                    if previous is None:
                        sidecar.unlink(missing_ok=True)
                    else:
                        write_json(sidecar, previous)
                    raise
        return {"name": target.name, "classes": classes}

    def save(self, upload: UploadFile, display_name: Optional[str] = None) -> dict:
        raw = upload.filename or ""
        name = Path(raw).name
        if raw != name or name.lower().startswith(".probe-") or not MODEL_NAME_RE.fullmatch(name) or name.endswith(".api"):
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
                stream_to_disk(upload.file, tmp, limit)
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
        if not MODEL_NAME_RE.fullmatch(name) or name.startswith(".probe-"):
            raise ApiError(404, "not_found", f"Model {name} không tồn tại")
        dest = (self.models_dir / name).resolve()
        root = self.models_dir.resolve()
        if dest.parent != root or dest.name != name or (self.models_dir / name).is_symlink():
            raise ApiError(404, "not_found", f"Model {name} không tồn tại")
        with self._lock, self._job_lock:
            if name.endswith(".api"):
                self._require_api(name)
            self._require_idle(name)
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
        return self._metadata(local, self._read_sidecar(name) or {})

    def resolve(self, name: str) -> str:
        if not MODEL_NAME_RE.fullmatch(name) or name.startswith(".probe-"):
            raise ApiError(
                422,
                "invalid_params",
                "Tên model không hợp lệ",
                missing=[],
                invalid=[{"field": "models", "reason": "chọn file .pt, .onnx, .zip hoặc API đã cấu hình"}],
            )
        local = self.models_dir / name
        if local.is_file() and local.resolve().name == name:
            return str(local.resolve())
        if name.endswith(".pt") and (ALLOW_ANY_MODEL or name in KNOWN_ULTRALYTICS):
            return name
        available = sorted(path.name for path in self.models_dir.glob("*") if not path.name.startswith(".probe-") and MODEL_NAME_RE.fullmatch(path.name))
        raise ApiError(
            400,
            "model_not_found",
            f"Model '{name}' không có trong workspace/models và không nằm trong whitelist",
            available=available,
        )
