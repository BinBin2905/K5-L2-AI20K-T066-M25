"""Tiện ích: logging, xử lý ZIP, ghi error report."""

from __future__ import annotations

import json
import logging
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any


class Logger:
    """Logger ghi cả console và file, với prefix [INFO]/[OK]/..."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        self._logger = logging.getLogger("prelabel")
        self._logger.setLevel(logging.DEBUG)
        self._logger.handlers.clear()

        fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                datefmt="%Y-%m-%d %H:%M:%S")

        # Console
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(fmt)
        self._logger.addHandler(ch)

        # File
        fh = logging.FileHandler(self.log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        self._logger.addHandler(fh)

    def info(self, msg: str) -> None:
        self._logger.info(f"[INFO] {msg}")

    def ok(self, msg: str) -> None:
        self._logger.info(f"[OK] {msg}")

    def warning(self, msg: str) -> None:
        self._logger.warning(f"[WARNING] {msg}")

    def error(self, msg: str) -> None:
        self._logger.error(f"[ERROR] {msg}")

    def progress(self, msg: str) -> None:
        self._logger.info(f"[PROGRESS] {msg}")


def resolve_input(input_path: Path, temp_dir: Path) -> Path:
    """Nếu input là ZIP, giải nén vào temp_dir và trả về thư mục chứa ảnh."""
    if input_path.suffix.lower() == ".zip":
        extract_to = temp_dir / "extracted"
        extract_to.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(input_path, "r") as zf:
            zf.extractall(extract_to)
        return extract_to

    if input_path.is_dir():
        return input_path

    raise ValueError(f"Input không hợp lệ: {input_path} (phải là folder hoặc .zip)")


def find_images(root: Path) -> list[Path]:
    """Tìm tất cả file ảnh trong thư mục (đệ quy)."""
    exts = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
    return sorted(
        p for p in root.rglob("*") if p.suffix.lower() in exts
    )


def write_json(path: Path, data: Any) -> None:
    """Ghi JSON an toàn (tạo thư mục cha nếu cần)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)