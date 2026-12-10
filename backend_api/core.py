# Settings, ApiError, sys.path một lần, helper dùng chung (json, path, stream, swap, phân trang).
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Request, UploadFile

ID_RE = re.compile(r"^[0-9a-f]{12}$")
MODEL_NAME_RE = re.compile(r"^[\w.\-]+\.pt$")
SLOT_RE = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
MAX_UPLOAD_FILES = 20000
MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024
MAX_MODEL_BYTES = 1 * 1024 * 1024 * 1024
MAX_CLASSES = 100
API_VERSION = "1.1.0"
SWAP_RETRY = 5
SWAP_DELAY = 0.2
PREVIEW_TIMEOUT = 600


class ApiError(Exception):
    def __init__(self, status: int, error: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status = status
        self.payload = {"error": error, "message": message, **extra}


def _parse_int_env(name: str, default: int) -> int:
    try:
        raw = int(os.environ.get(name, "").strip() or default)
        return raw if raw > 0 else default
    except (TypeError, ValueError):
        return default


class Settings:
    def __init__(self) -> None:
        self.workspace = Path(os.environ.get("WORKSPACE", "./workspace")).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        default_script = Path(__file__).resolve().parent.parent / "script"
        self.script_dir = Path(os.environ.get("SCRIPT_DIR", str(default_script))).resolve()
        if str(self.script_dir) not in sys.path:
            sys.path.insert(0, str(self.script_dir))
        self.version = API_VERSION
        self.max_upload_files = _parse_int_env("MAX_FILES_PER_UPLOAD", MAX_UPLOAD_FILES)
        self.max_upload_bytes = _parse_int_env("MAX_UPLOAD_BYTES", MAX_UPLOAD_BYTES)
        self.max_model_bytes = MAX_MODEL_BYTES
        self.max_classes = MAX_CLASSES
        roots = os.environ.get("ALLOWED_IMPORT_ROOTS", "")
        self.allowed_import_roots = [
            Path(item.strip()).resolve()
            for item in roots.split(";")
            if item.strip()
        ]
        self.image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
        self.gt_exts = {".json", ".txt", ".xml"}
        self.health = _probe_health(self.version)

    @property
    def uploads_root(self) -> Path:
        return self.workspace / "uploads"

    @property
    def meta_root(self) -> Path:
        return self.workspace / "uploads_meta"

    @property
    def jobs_root(self) -> Path:
        return self.workspace / "jobs"

    @property
    def models_dir(self) -> Path:
        return self.workspace / "models"

    @property
    def series_root(self) -> Path:
        return self.workspace / "series"


def _probe_health(version: str) -> dict:
    cuda = False
    gpu_name = None
    try:
        import torch

        cuda = bool(torch.cuda.is_available())
        if cuda:
            gpu_name = torch.cuda.get_device_name(0)
    except Exception:
        cuda = False
        gpu_name = None
    return {"status": "ok", "cuda_available": cuda, "gpu_name": gpu_name, "version": version}


settings = Settings()
_services: Any = None


def set_services(services: Any) -> None:
    global _services
    _services = services


def get_services() -> Any:
    if _services is None:
        raise RuntimeError("Services chưa khởi tạo")
    return _services


def check_id(value: str, kind: str = "id") -> str:
    if not value or not ID_RE.match(value):
        raise ApiError(404, "not_found", f"{kind} không hợp lệ hoặc không tồn tại")
    return value


def require_id(param: str) -> Callable:
    def _dep(request: Request) -> str:
        return check_id(str(request.path_params.get(param, "")), param)

    return _dep


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def warning(code: str, message: str) -> dict:
    return {"code": code, "message": message}


def finite_or_none(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return number


def read_json(path: Path) -> Optional[Any]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    tmp.replace(path)


def safe_join(base: Path, rel: str) -> Path:
    root = base.resolve()
    if not root.is_dir():
        raise ApiError(404, "not_found", "Thư mục không tồn tại")
    target = (root / rel).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ApiError(404, "not_found", "File không tồn tại")
    return target


def stream_to_disk(upload: UploadFile, dest: Path, max_bytes: int) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with open(dest, "wb") as out:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            written += len(chunk)
            if written > max_bytes:
                raise ApiError(400, "too_large", "Dung lượng vượt giới hạn")
            out.write(chunk)
    return written


def _rename_with_retry(src: Path, dest: Path) -> None:
    last: Optional[Exception] = None
    for _ in range(SWAP_RETRY):
        try:
            src.rename(dest)
            return
        except (PermissionError, OSError) as exc:
            last = exc
            time.sleep(SWAP_DELAY)
    if last is not None:
        raise last


def swap_dir(src: Path, dest: Path) -> None:
    """Đưa src vào đúng chỗ dest. Lỗi thì khôi phục dest cũ. Retry cho Windows."""
    bak = dest.with_name(f".{dest.name}.bak")
    if bak.exists():
        shutil.rmtree(bak, ignore_errors=True)
    moved_old = False
    if dest.exists():
        _rename_with_retry(dest, bak)
        moved_old = True
    try:
        _rename_with_retry(src, dest)
    except Exception:
        if not dest.exists() and moved_old and bak.exists():
            try:
                _rename_with_retry(bak, dest)
            except Exception:
                pass
        raise
    shutil.rmtree(bak, ignore_errors=True)


def kill_process_tree(pid: int) -> None:
    """Windows: taskkill /T /F; POSIX: killpg fallback."""
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(int(pid))],
                check=False,
                capture_output=True,
            )
        except OSError:
            pass
        return
    try:
        import signal

        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except OSError:
        pass


def paginate(items: list, offset: int, limit: int) -> dict:
    return {"total": len(items), "items": items[offset : offset + limit]}