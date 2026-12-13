"""Process-local notification snapshots for the single Uvicorn worker."""
from __future__ import annotations

import asyncio
import logging
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4

from starlette.datastructures import Headers
from starlette.requests import ClientDisconnect

log = logging.getLogger(__name__)
ACTIVE = {"queued", "uploading", "processing", "running"}
CLIENT_ID = re.compile(r"[a-f0-9]{32}")
TERMINAL_LIMIT = 128


class EventStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._sequence = time.time_ns()
        self._records: dict[str, tuple[int, float, dict]] = {}
        self._finished: dict[str, None] = {}
        self._history: deque[tuple[int, float, dict]] = deque(maxlen=256)

    def publish(self, event_id: str, kind: str, state: str, **details) -> None:
        event = {"id": event_id, "kind": kind, "state": state, **details}
        with self._lock:
            previous = self._records.get(event_id)
            if previous and (previous[2] == event or previous[2]["state"] not in ACTIVE):
                return
            self._sequence += 1
            record = (self._sequence, time.monotonic(), event)
            self._records[event_id] = record
            self._history.append(record)
            if state not in ACTIVE:
                self._finished[event_id] = None
                if len(self._finished) > TERMINAL_LIMIT:
                    oldest = next(iter(self._finished))
                    self._finished.pop(oldest)
                    self._records.pop(oldest, None)
        if not previous or previous[2]["state"] != state:
            log.info("Event id=%s kind=%s state=%s", event_id, kind, state)

    def snapshot(self, after: int | None) -> tuple[int, list[tuple[int, dict]]]:
        with self._lock:
            now = time.monotonic()
            if after is not None and after <= self._sequence:
                rows = {seq: event for seq, _, event in self._history if seq > after}
                rows.update((seq, event) for seq, _, event in self._records.values() if seq > after)
            else:
                rows = {seq: event for seq, at, event in self._records.values()
                        if event["state"] in ACTIVE or now - at < 15}
            return self._sequence, sorted(rows.items())


events = EventStore()


def publish_job(job: dict) -> None:
    state = job["status"]
    progress = job.get("progress") or {}
    done, total = progress.get("done", 0), progress.get("total", 0)
    percent = progress.get("percent") if total else None
    eta = None
    if state == "running" and 0 < done < total and job.get("started_at"):
        elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(job["started_at"])).total_seconds()
        if elapsed > 0:
            eta = int(elapsed * (total - done) / done)
    events.publish(f"job:{job['job_id']}", "job", state, group_id=job.get("group_id"),
                   label=job["model"], stage=progress.get("stage"), progress=percent, eta_seconds=eta,
                   runtime_state=(job.get("model_meta") or {}).get("runtime_state"))


class UploadEventsMiddleware:
    """Observe multipart ASGI messages without changing body handling."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path, method = scope["path"], scope["method"]
        multipart = Headers(scope=scope)
        upload = method == "POST" and path in {"/uploads", "/uploads/pair", "/uploads/from-path", "/models"}
        upload = upload or method == "PUT" and path.startswith("/uploads/")
        if not upload:
            return await self.app(scope, receive, send)
        client_id = multipart.get("x-event-id", "")
        eid = f"upload:{client_id if CLIENT_ID.fullmatch(client_id) else uuid4().hex}"
        label = "model" if path == "/models" else "ảnh + GT" if path == "/uploads/pair" else "dữ liệu"
        total = multipart.get("content-length", "")
        total = int(total) if total.isascii() and total.isdigit() and len(total) <= 12 else 0
        start, last = time.monotonic(), 0.0
        received = 0
        sending_file = multipart.get("content-type", "").lower().startswith("multipart/form-data")
        reading = sending_file
        event_state = "uploading" if sending_file else "processing"

        def report(state: str, **details):
            nonlocal event_state
            event_state = state
            events.publish(eid, "upload", state, label=label, **details)

        report(event_state)

        async def tracked_receive():
            nonlocal received, last, reading
            message = await receive()
            if message["type"] == "http.disconnect" and reading:
                report("cancelled")
            elif message["type"] == "http.request" and reading:
                received += len(message.get("body", b""))
                now = time.monotonic()
                if not message.get("more_body", False):
                    reading = False
                    report("processing")
                elif total and received > 0 and now - last >= .5:
                    last = now
                    report("uploading", progress=round(min(100, 100 * received / total), 1),
                           eta_seconds=round(max(0, total - received) * (now - start) / received))
            return message

        async def tracked_send(message):
            if message["type"] == "http.response.start" and event_state in ACTIVE:
                status = message["status"]
                report("done" if status < 400 else "failed")
            await send(message)

        try:
            return await self.app(scope, tracked_receive, tracked_send)
        except (ClientDisconnect, asyncio.CancelledError):
            if event_state in ACTIVE:
                report("cancelled" if reading else "failed")
            raise
        except Exception:
            if event_state in ACTIVE:
                report("failed")
            raise
