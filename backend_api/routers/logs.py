"""Read the local API log and its rotating backups."""
from __future__ import annotations

import os
import re
import socket
from ipaddress import ip_address
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from backend_api.core import ApiError, settings
from backend_api.logging_conf import LOG_BACKUPS, LOG_MAX_BYTES

LEVEL = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
FILES = ("api.log", *(f"api.log.{i}" for i in range(1, LOG_BACKUPS + 1)))
HEADER = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \| (DEBUG|INFO|WARNING|ERROR|CRITICAL)\s* \| ([\w.]+) \| (.*)$"
)
MESSAGE_LIMIT = 4000


class LogFile(BaseModel):
    name: str
    size: int


class LogEntry(BaseModel):
    time: str
    level: LEVEL
    source: str
    message: str


class LogPage(BaseModel):
    entries: list[LogEntry]
    sources: list[str]
    total: int
    truncated: bool


def _compose_gateway():
    # Compose publishes the API on host loopback only. Docker NAT uses the bridge gateway.
    if os.getenv("M25_LOOPBACK_BRIDGE") == "1":
        try:
            for line in Path("/proc/net/route").read_text().splitlines()[1:]:
                _, destination, gateway, *_ = line.split()
                if destination == "00000000" and gateway != "00000000":
                    return ip_address(bytes.fromhex(gateway)[::-1])
        except (OSError, ValueError):
            pass
    return None


BRIDGE = _compose_gateway()


def require_local(request: Request) -> None:
    try:
        peer = ip_address(request.client.host) if request.client else None
        local = peer is not None and (peer.is_loopback or peer == BRIDGE)
        if not local and BRIDGE is not None and peer is not None:
            # Nginx appends its actual client after any user-supplied addresses.
            forwarded = request.headers.getlist("x-forwarded-for")
            if len(forwarded) == 1 and str(peer) == socket.gethostbyname("frontend"):
                client = ip_address(forwarded[0].rsplit(",", 1)[-1].strip())
                local = client.is_loopback or client == BRIDGE
    except (ValueError, OSError):
        local = False
    if not local:
        raise ApiError(403, "local_only", "API tra cứu log chỉ mở trên máy chạy backend")


router = APIRouter(dependencies=[Depends(require_local)])


def log_path(workspace: Path, name: str) -> Path:
    if name not in FILES:
        raise ApiError(404, "not_found", "Không tìm thấy file log")
    path = workspace / name
    if path.is_symlink() or not path.is_file():
        raise ApiError(404, "not_found", "Không tìm thấy file log")
    return path


def read_records(path: Path) -> tuple[list[LogEntry], bool]:
    try:
        with path.open("rb") as stream:
            size = stream.seek(0, 2)
            truncated = size > LOG_MAX_BYTES
            stream.seek(max(0, size - LOG_MAX_BYTES))
            data = stream.read(LOG_MAX_BYTES)
    except FileNotFoundError as exc:
        raise ApiError(404, "not_found", "File log đã xoay vòng. Hãy làm mới danh sách.") from exc
    if truncated:
        data = data.partition(b"\n")[2]

    rows = []
    fields = None
    message = []
    for line in data.decode("utf-8", errors="replace").splitlines():
        header = HEADER.fullmatch(line)
        if header:
            if fields:
                rows.append(LogEntry(**fields, message="\n".join(message)))
            time, level, source, text = header.groups()
            fields = {"time": time, "level": level, "source": source}
            message = [text]
        elif fields:
            message.append(line)
    if fields:
        rows.append(LogEntry(**fields, message="\n".join(message)))
    return rows, truncated


@router.get("/logs/files")
def list_log_files() -> list[LogFile]:
    files = []
    for name in FILES:
        try:
            path = log_path(settings.workspace, name)
            files.append(LogFile(name=name, size=path.stat().st_size))
        except (ApiError, FileNotFoundError):
            continue
    return files


@router.get("/logs")
def list_logs(
    file: str = "api.log",
    level: LEVEL | None = None,
    source: Annotated[str, Query(max_length=150)] = "",
    q: Annotated[str, Query(max_length=200)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> LogPage:
    rows, truncated = read_records(log_path(settings.workspace, file))
    needle = q.strip().casefold()
    matches = [
        row for row in reversed(rows)
        if (not level or row.level == level)
        and (not source or row.source == source)
        and (not needle or needle in f"{row.time} {row.level} {row.source} {row.message}".casefold())
    ]
    entries = []
    for row in matches[offset:offset + limit]:
        if len(row.message) > MESSAGE_LIMIT:
            row = row.model_copy(update={"message": row.message[:MESSAGE_LIMIT] + "\n… [rút gọn]"})
        entries.append(row)
    return LogPage(entries=entries, sources=sorted({row.source for row in rows}),
                   total=len(matches), truncated=truncated)
