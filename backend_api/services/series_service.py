from __future__ import annotations

import logging
import threading
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from backend_api.core import (
    ApiError, Settings, check_id, now_iso, paginate, read_json, write_json,
)

log = logging.getLogger("prelabel_api")


class SeriesService:
    def __init__(self, settings: Settings,
                 require_upload: Callable[[str, str], dict],
                 jobs: Any) -> None:
        self.settings = settings
        self.require_upload = require_upload
        self.jobs = jobs
        self.root = settings.series_root
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._cache: dict[str, dict] = {}
        self._load_all()

    def _load_all(self) -> None:
        for path in self.root.glob("*.json"):
            data = read_json(path)
            if isinstance(data, dict) and data.get("id"):
                self._cache[data["id"]] = data

    def _path(self, sid: str) -> Path:
        return self.root / f"{sid}.json"

    def _write(self, data: dict) -> None:
        write_json(self._path(data["id"]), data)

    def create(self, body: dict) -> dict:
        images = self.require_upload(body["images_upload_id"], "images")
        gt = self.require_upload(body["gt_upload_id"], "gt")
        if gt.get("linked_upload_id") != images["upload_id"]:
            raise ApiError(409, "dataset_mismatch", "GT không liên kết với images upload đã chọn")
        sid = uuid.uuid4().hex[:12]
        with self._lock:
            data = {
                "id": sid,
                "name": body.get("name") or f"Series {sid}",
                "description": body.get("description") or "",
                "created_at": now_iso(),
                "last_round": 0,
                "config": {
                    "classes": body.get("classes"),
                    "skip_missing_gt": body.get("skip_missing_gt", True),
                    "conf_threshold": body.get("conf_threshold", 0.25),
                    "eval_conf": body.get("eval_conf", 0.001),
                    "iou_threshold": body.get("iou_threshold", 0.7),
                    "correction_iou": body.get("correction_iou", 0.5),
                    "device": body.get("device", "cuda"),
                },
                "dataset": {
                    "images_upload_id": images["upload_id"],
                    "images_name": images.get("name"),
                    "images_hash": images.get("content_hash"),
                    "images_revision": images.get("revision"),
                    "gt_upload_id": gt["upload_id"],
                    "gt_name": gt.get("name"),
                    "gt_hash": gt.get("content_hash"),
                    "gt_revision": gt.get("revision"),
                },
                "rounds": [],  # [{round, group_id, label, note, job_ids, status}]
            }
            self._cache[sid] = data
            self._write(data)
        return self.public(data)

    def list(self, offset: int, limit: int) -> dict:
        with self._lock:
            rows = [self._list_row(d) for d in
                    sorted(self._cache.values(), key=lambda d: d["created_at"], reverse=True)]
        return paginate(rows, offset, limit)

    def _list_row(self, d: dict) -> dict:
        latest = None
        if d["rounds"]:
            latest = d["rounds"][-1]
        return {"id": d["id"], "name": d["name"], "rounds": d["last_round"],
                "latest_round_status": latest["status"] if latest else None,
                "created_at": d["created_at"]}

    def public(self, d: dict, with_rounds: bool = True) -> dict:
        body = {
            "id": d["id"], "name": d["name"], "description": d["description"],
            "created_at": d["created_at"], "last_round": d["last_round"],
            "config": d["config"], "dataset": d["dataset"],
        }
        if with_rounds:
            body["rounds"] = [self._round_summary(r) for r in d["rounds"]]
        return body

    def _round_summary(self, r: dict) -> dict:
        return {"round": r["round"], "group_id": r["group_id"],
                "label": r.get("label"), "status": r["status"],
                "n_jobs": len(r.get("job_ids") or [])}

    def get(self, sid: str) -> dict:
        check_id(sid, "series_id")
        with self._lock:
            d = self._cache.get(sid)
            if d is None:
                raise ApiError(404, "not_found", f"Series {sid} không tồn tại")
            return d

    def update(self, sid: str, name: Optional[str], description: Optional[str]) -> dict:
        d = self.get(sid)
        with self._lock:
            if name is not None: d["name"] = name
            if description is not None: d["description"] = description
            self._write(d)
        return self.public(d)

    def delete(self, sid: str, delete_jobs: bool = False) -> None:
        d = self.get(sid)
        busy = [jid for r in d["rounds"] for jid in r.get("job_ids") or []
                if self._job_status(jid) in ("queued", "running")]
        if busy and delete_jobs:
            raise ApiError(409, "conflict", "Còn job đang chạy trong series", job_ids=busy)
        with self._lock:
            for r in d["rounds"]:
                for jid in r.get("job_ids") or []:
                    if delete_jobs:
                        self.jobs.delete(jid)
                    else:
                        j = self.jobs._jobs.get(jid)
                        if j:
                            j["series_id"] = None
                            j["round"] = None
                            j["slot"] = None
            self._cache.pop(sid, None)
            self._path(sid).unlink(missing_ok=True)

    def _job_status(self, jid: str) -> Optional[str]:
        j = self.jobs._jobs.get(jid)
        return j["status"] if j else None

    # -------- round helpers used by JobService --------
    def begin_round(self, sid: str, group_id: str) -> int:
        d = self.get(sid)
        with self._lock:
            nxt = int(d.get("last_round") or 0) + 1
            d["last_round"] = nxt
            self._write(d)
            return nxt

    def commit_round(self, sid: str, round_no: int, group_id: str,
                     label: Optional[str], note: Optional[str]) -> None:
        d = self.get(sid)
        with self._lock:
            d["rounds"].append({
                "round": round_no, "group_id": group_id,
                "label": label, "note": note,
                "job_ids": [], "status": "queued",
            })
            self._write(d)

    def register_job(self, sid: str, round_no: int, job_id: str) -> None:
        d = self.get(sid)
        with self._lock:
            for r in d["rounds"]:
                if r["round"] == round_no:
                    r.setdefault("job_ids", []).append(job_id)
                    break
            self._write(d)

    def check_dataset(self, sid: str, images_upload_id: str, gt_upload_id: str) -> None:
        d = self.get(sid)
        snap = d["dataset"]
        for key, uid in (("images", images_upload_id), ("gt", gt_upload_id)):
            cur = self.require_upload(uid, "images" if key == "images" else "gt")
            if (snap.get(f"{key}_hash") != cur.get("content_hash")
                    or snap.get(f"{key}_revision") != cur.get("revision")):
                raise ApiError(409, "dataset_changed",
                    "Upload đã đổi nội dung so với snapshot series. Tạo series mới.")
