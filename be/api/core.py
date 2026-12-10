import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Path as FastApiPath

ID_REGEX = re.compile(r"^[0-9a-f]{12}$")

VALID_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
VALID_GT_EXTS = {".json", ".txt", ".xml"}
VALID_ANN_FORMATS = {"yolo", "coco", "voc", "supervisely", "datasetninja"}

WHITELISTED_MODELS = {
    "rtdetr-l",
    "rtdetr-x",
    *(f"yolo{version}{size}" for version in (11, 12, 26) for size in "nsmlx"),
}


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parent.parent
        self.workspace_dir = Path(os.getenv("WORKSPACE", str(self.project_root / "workspace"))).resolve()
        self.script_dir = Path(os.getenv("SCRIPT_DIR", str(self.project_root / "script"))).resolve()
        self.allow_any_model = os.getenv("ALLOW_ANY_MODEL", "0") == "1"
        self.version = "1.0.0"

        self.models_dir = self.workspace_dir / "models"
        self.uploads_dir = self.workspace_dir / "uploads"
        self.uploads_meta_dir = self.workspace_dir / "uploads_meta"
        self.jobs_dir = self.workspace_dir / "jobs"
        self.log_file = self.workspace_dir / "api.log"

    def ensure_dirs(self) -> None:
        for d in (
            self.workspace_dir,
            self.models_dir,
            self.uploads_dir,
            self.uploads_meta_dir,
            self.jobs_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


class ApiError(Exception):
    """Unified API error raised by services and handled globally."""

    def __init__(self, status_code: int, error: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error = error
        self.message = message
        self.extra = extra

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"error": self.error, "message": self.message}
        payload.update(self.extra)
        return payload


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def check_id(id_value: str) -> str:
    if not ID_REGEX.match(id_value):
        raise ApiError(404, "not_found", f"Không tìm thấy tài nguyên với id: {id_value}")
    return id_value


def validate_upload_id_param(upload_id: str = FastApiPath(...)) -> str:
    return check_id(upload_id)


def validate_job_id_param(job_id: str = FastApiPath(...)) -> str:
    return check_id(job_id)


def sanitize_json(obj: Any) -> Any:
    """Recursively replace NaN/Inf floats with None for valid JSON output."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_json(v) for v in obj]
    if isinstance(obj, tuple):
        return [sanitize_json(v) for v in obj]
    return obj


def is_safe_rel_path(rel_path: str) -> bool:
    """Check if a relative path is free from traversal, absolute paths, __MACOSX, and hidden files."""
    if not rel_path or rel_path.startswith("/") or rel_path.startswith("\\"):
        return False
    # Reject Windows drive letters like C:\
    if len(rel_path) >= 2 and rel_path[1] == ":":
        return False
    norm = rel_path.replace("\\", "/")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts:
        return False
    for part in parts:
        if part == ".." or part == "__MACOSX" or part.startswith("."):
            return False
    return True


def safe_resolve(base_dir: Path, rel_path: str) -> Path:
    """Resolve rel_path inside base_dir safely against path traversal."""
    if not is_safe_rel_path(rel_path):
        raise ApiError(400, "invalid_path", f"Đường dẫn không hợp lệ: {rel_path}")
    base_resolved = base_dir.resolve()
    target = (base_resolved / rel_path).resolve()
    if not target.is_relative_to(base_resolved):
        raise ApiError(400, "invalid_path", f"Đường dẫn vượt quá phạm vi cho phép: {rel_path}")
    return target


BUNDLED_MODEL_FILES = {
    "yolo26m.pt": "yolo26m_prelabel",
    "rtdetr-l.pt": "rtdetr_prelabel",
}


def bundled_models(project_root: Path) -> dict[str, Path]:
    """Return model weights bundled in each pipeline directory."""
    paths = {
        name: project_root.parent / folder / name
        for name, folder in BUNDLED_MODEL_FILES.items()
    }
    return {name: path for name, path in paths.items() if path.is_file()}
