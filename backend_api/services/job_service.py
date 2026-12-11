# JobService + 1 worker GPU. Import PipelineConfig và PreLabelPipeline ở đầu file.
from __future__ import annotations

import logging
import queue
import shutil
import threading
import time
import traceback
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from backend_api.core import ApiError, Settings, SLOT_RE, check_id, now_iso, paginate, read_json, safe_join, warning, write_json
from backend_api.events import publish_job
from backend_api.schemas.jobs import JobCreateRequest, JobPatchRequest, ModelSpec
from script.config import PipelineConfig
from script.pipeline import PreLabelPipeline

log = logging.getLogger(__name__)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
METRIC_KEYS = ("mAP", "mAP_50", "mAP_75", "latency_ms", "correction_rate")
FAIRNESS_KEYS = (
    "images_upload_id", "images_hash",
    "gt_upload_id", "gt_hash",
    "classes",
    "skip_missing_gt", "conf_threshold", "eval_conf",
    "iou_threshold", "correction_iou",
)


class JobService:
    def __init__(
        self,
        settings: Settings,
        require_upload: Callable[[str, str], dict],
        resolve_model: Callable[[str], str], series=None
    ) -> None:
        self.settings = settings
        self.require_upload = require_upload
        self.resolve_model = resolve_model
        self.jobs_root = settings.jobs_root
        self.uploads_root = settings.uploads_root
        self.jobs_root.mkdir(parents=True, exist_ok=True)
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._queue: queue.Queue[str] = queue.Queue()
        self._cancel: dict[str, threading.Event] = {}
        self._last_disk: dict[str, float] = {}
        self._reserved: set[str] = set()
        self._restore()
        self._worker = threading.Thread(target=self._loop, daemon=True, name="gpu-worker")
        self._worker.start()
        self.series = series

    def bind_series(self, series) -> None:
        self.series = series


    def jobs_using(self, upload_id: str) -> list[str]:
        with self._lock:
            return self._using_locked({upload_id}, None)

    def jobs_using_model(self, name: str) -> list[str]:
        with self._lock:
            return self._using_locked(set(), name)

    def reserve_uploads(self, upload_ids: list[str]) -> list[str]:
        with self._lock:
            busy = self._using_locked(set(upload_ids), None)
            if busy:
                return busy
            self._reserved.update(upload_ids)
            return []

    def release_uploads(self, upload_ids: list[str]) -> None:
        with self._lock:
            self._reserved.difference_update(upload_ids)

     # ------------- create -------------
    
    def create(self, body: JobCreateRequest) -> tuple[dict, int]:
        # 1. Chuẩn hoá models[] thành [(spec, kind)] với kind='new'|'reuse'
        specs = []
        for idx, raw in enumerate(body.models):
            if isinstance(raw, str):
                spec = ModelSpec(model=raw)
            else:
                spec = raw
            kind = "reuse" if spec.job_id else "new"
            specs.append((spec, kind))

        # 2. Xử lý Series (nếu có)
        series = None
        if body.series_id:
            series = self._require_series(body.series_id)
        elif any(k == "reuse" for _, k in specs):
            raise ApiError(400, "invalid_request", "job_id chỉ hợp lệ khi có series_id")

        # 3. Xác định Dataset và Config (từ Series, từ from_job_id, hoặc từ body)
        if series:
            dataset = self._dataset_from_series(series)
            cfg_defaults = self._config_from_series(series, body)
        else:
            if body.from_job_id:
                prev = self._must(body.from_job_id)
                # Kế thừa config cũ, ghi đè bằng các field có trong request
                cfg_defaults = {**prev["config"], **_body_overrides(body, explicit_only=True)}
            else:
                cfg_defaults = _body_overrides(body)
            
            # Snapshot dataset cho job rời
            images_id = cfg_defaults.get("images_upload_id")
            gt_id = cfg_defaults.get("gt_upload_id")
            dataset = self._snapshot_dataset(images_id, gt_id)

        images_id = cfg_defaults.get("images_upload_id")
        gt_id = cfg_defaults.get("gt_upload_id")
        
        # Validate uploads
        check_id(images_id, "images_upload_id")
        self.require_upload(images_id, "images")
        if gt_id:
            check_id(gt_id, "gt_upload_id")
            gt_meta = self.require_upload(gt_id, "gt")
            if gt_meta.get("linked_upload_id") != images_id:
                raise ApiError(409, "dataset_mismatch", "GT không liên kết với images upload đã chọn")

        # 4. Xử lý Slot (A, B...)
        resolved = []
        for idx, (spec, kind) in enumerate(specs):
            slot = spec.slot or ("A" if idx == 0 else "B")
            if not SLOT_RE.match(slot):
                raise ApiError(422, "invalid_params", f"slot {slot!r} không hợp lệ")
            resolved.append((spec, kind, slot))
        
        slots = [s for _, _, s in resolved]
        if len(set(slots)) != len(slots):
            raise ApiError(409, "slot_conflict", f"slot trùng trong lượt: {slots}")

        # 5. Validate các job được tái sử dụng (reuse)
        reused_jobs = []
        for spec, kind, slot in resolved:
            if kind == "reuse":
                old = self._must(spec.job_id)
                if old["status"] != "done":
                    raise ApiError(409, "job_not_done", f"Job {spec.job_id} chưa done")
                if old.get("series_id"):
                    raise ApiError(409, "already_in_series", f"Job {spec.job_id} đã thuộc series")
                if not self._same_dataset(old, dataset):
                    raise ApiError(409, "unfair_compare",
                        "Dataset của job cũ khác snapshot series",
                        diff=self._dataset_diff(old, dataset))
                reused_jobs.append((old, slot))

        model_paths = {}
        for spec, kind, _ in resolved:
            if kind == "new":
                if not spec.model:
                    raise ApiError(422, "invalid_params", "model bắt buộc khi không dùng job_id")
                model_paths[spec.model] = self.resolve_model(spec.model)

        # 6. Cấp phát Group ID và Round Number
        group_id = uuid.uuid4().hex[:12]
        round_no = None

        created = []
        has_new_jobs = False

        # 7. Tạo mới / Gắn job (Trong Lock)
        with self._lock:
            # Reserve uploads
            upload_ids = [images_id] + ([gt_id] if gt_id else [])
            if any(item in self._reserved for item in upload_ids):
                raise ApiError(409, "upload_in_use", "Upload đang được sửa hoặc xóa")

            if series:
                round_no = self.series.begin_round(series["id"], group_id)
                self.series.commit_round(series["id"], round_no, group_id,
                                         label=body.round_label, note=body.note)

            # 7.1. Tạo Job mới
            for spec, kind, slot in resolved:
                if kind == "reuse":
                    continue
                
                name = spec.model
                model_path = model_paths[name]
                model_meta = self.models_meta(name) if hasattr(self, "models_meta") else {}
                
                job_id = uuid.uuid4().hex[:12]
                job_dir = self.jobs_root / job_id
                job_dir.mkdir(parents=True, exist_ok=True)
                
                # Ghi đè class_map per-model (A5)
                class_map = spec.class_map if spec.class_map is not None else cfg_defaults.get("class_map")
                config = {
                    "model": name,
                    "images_upload_id": images_id,
                    "gt_upload_id": gt_id,
                    "classes": cfg_defaults.get("classes"),
                    "class_map": class_map,
                    "skip_missing_gt": cfg_defaults.get("skip_missing_gt", True),
                    "conf_threshold": cfg_defaults.get("conf_threshold", 0.25),
                    "eval_conf": cfg_defaults.get("eval_conf", 0.001),
                    "iou_threshold": cfg_defaults.get("iou_threshold", 0.7),
                    "correction_iou": cfg_defaults.get("correction_iou", 0.5),
                    "device": cfg_defaults.get("device", "cuda"),
                    "framework": cfg_defaults.get("framework", "ultralytics"),
                }
                if class_map is not None:
                    write_json(job_dir / "class_map.json", class_map)

                job = {
                    "job_id": job_id, 
                    "group_id": group_id, 
                    "model": name,
                    "model_path": model_path, 
                    "model_stem": Path(model_path).stem,
                    "status": "queued",
                    "progress": {"done": 0, "total": 0, "percent": 0.0},
                    "counters": {"processed": 0, "failed": 0, "missing_gt": 0},
                    "created_at": now_iso(), 
                    "started_at": None, 
                    "finished_at": None,
                    "config": config,
                    "dataset": dataset,
                    "model_meta": model_meta,
                    "series_id": series["id"] if series else None,
                    "round": round_no, 
                    "slot": slot,
                    "label": spec.label or body.round_label,
                    "note": body.note,
                    "paths": {},
                    "warnings": [] if gt_id else [warning("no_gt", "Không có GT: mAP và correction_rate là null.")],
                    "error": None, 
                    "metrics_brief": None,
                }
                
                self._jobs[job_id] = job
                self._cancel[job_id] = threading.Event()
                self._write_job(job)
                self._queue.put(job_id)
                
                # Đăng ký job vào series (nếu có)
                if series:
                    self.series.register_job(series["id"], round_no, job_id)
                
                created.append({
                    "job_id": job_id, 
                    "model": name,
                    "status": "queued", 
                    "slot": slot
                })
                has_new_jobs = True
                log.info("Job queued id=%s model=%s group=%s slot=%s", job_id, name, group_id, slot)

            # 7.2. Gắn các job đã có vào series/group
            if series:
                for old, slot in reused_jobs:
                    old["series_id"] = series["id"]
                    old["round"] = round_no
                    old["slot"] = slot
                    old["group_id"] = group_id
                    old["label"] = old.get("label")  # Giữ nguyên label cũ
                    self._write_job(old)
                    self.series.register_job(series["id"], round_no, old["job_id"])
                    created.append({
                        "job_id": old["job_id"], 
                        "model": old["model"],
                        "status": old["status"], 
                        "slot": slot
                    })

        status_code = 202 if has_new_jobs else 200
        
        return {
            "group_id": group_id, 
            "series_id": series["id"] if series else None,
            "round": round_no, 
            "jobs": created
        }, status_code

     # ------------- list/get -------------
    
    # ------------ list/get -------------
    def list_jobs(self, series_id=None, group_id=None, status=None, model=None,
                  images_upload_id=None, gt_upload_id=None,
                  offset=0, limit=50) -> dict:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda j: j["created_at"], reverse=True)
            queue_order = [jid for jid in list(self._queue.queue)]
            def _match(j):
                if series_id and j.get("series_id") != series_id: return False
                if group_id and j.get("group_id") != group_id: return False
                if status and j["status"] != status: return False
                if model and j["model"] != model: return False
                if images_upload_id and j["config"].get("images_upload_id") != images_upload_id: return False
                if gt_upload_id and j["config"].get("gt_upload_id") != gt_upload_id: return False
                return True
            filtered = [j for j in jobs if _match(j)]
            total = len(filtered)
            page = filtered[offset : offset + limit]
            items = []
            for j in page:
                row = self._list_row(j)
                if j["status"] == "queued" and j["job_id"] in queue_order:
                    row["queue_position"] = queue_order.index(j["job_id"]) + 1
                items.append(row)
            return {"total": total, "items": items}

    def get(self, job_id: str) -> dict:
        job = self._must(job_id)
        return self._public(job)

    def cancel(self, job_id: str) -> dict:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise ApiError(404, "not_found", f"Job {job_id} không tồn tại")
            if job["status"] in ("done", "failed", "cancelled"):
                raise ApiError(409, "conflict", f"Job đã ở trạng thái {job['status']}")
            event = self._cancel.get(job_id)
            if event is not None:
                event.set()
            if job["status"] == "queued":
                job["status"] = "cancelled"
                job["finished_at"] = now_iso()
                self._write_job(job)
                log.info("Job cancelled id=%s (queued)", job_id)
            else:
                log.info("Cancel requested job=%s", job_id)
        return {"ok": True}

    def result(self, job_id: str) -> dict:
        job = self._must(job_id)
        summary, per_image, errors, class_resolution = self._read_reports(job)
        ok = job["status"] == "done" or (job["status"] == "cancelled" and summary is not None)
        if not ok:
            raise ApiError(409, "conflict", f"Job status={job['status']}, chưa có result")
        return {
            "summary": summary or {},
            "per_image": per_image,
            "errors": errors,
            "class_resolution": class_resolution,
        }

    def logs(self, job_id: str, tail: int) -> dict:
        job = self._must(job_id)
        path = self._log_path(job)
        if path is None or not path.is_file():
            return {"lines": []}
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return {"lines": lines[-tail:]}

    def list_images(self, job_id: str, kind: str, offset: int, limit: int) -> dict:
        job = self._must(job_id)
        paths = job.get("paths") or {}
        job_dir = self.jobs_root / job_id
        if kind == "preview":
            directory = Path(paths["preview"]) if paths.get("preview") else None
            files = _files(directory, IMAGE_EXTS)
        elif kind == "prelabel":
            directory = Path(paths["prelabel"]) if paths.get("prelabel") else None
            files = _files(directory, {".txt"})
        elif kind == "compare":
            directory = job_dir / "preview_compare"
            files = _compare_images(directory)
        else:
            raise ApiError(400, "invalid_kind", "kind phải là preview, prelabel hoặc compare")
        root = directory.resolve() if directory is not None and directory.is_dir() else None
        rows = []
        job_root = job_dir.resolve()
        for path in files:
            try:
                url_rel = path.resolve().relative_to(job_root).as_posix()
            except ValueError:
                continue
            name = path.resolve().relative_to(root).as_posix() if root is not None else path.name
            rows.append({"name": name, "url": f"/jobs/{job_id}/files/{url_rel}"})
        return paginate(rows, offset, limit)

    def resolve_file(self, job_id: str, rel_path: str) -> Path:
        self._must(job_id)
        return safe_join(self.jobs_root / job_id, rel_path)

    # ------------- patch/delete -------------
    def patch(self, job_id: str, body: JobPatchRequest) -> dict:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise ApiError(404, "not_found", f"Job {job_id} không tồn tại")
            if body.label is not None:
                job["label"] = body.label or None
            if body.note is not None:
                job["note"] = body.note or None
            if "series_id" in body.model_fields_set:
                if body.series_id is None:
                    if job["status"] in ("queued", "running"):
                        raise ApiError(409, "conflict", "Không gỡ series khi job đang chạy")
                    job["series_id"] = None
                    job["round"] = None
                    job["slot"] = None
                else:
                    # gắn vào series qua PATCH bị cấm
                    raise ApiError(400, "invalid_request",
                                   "Dùng POST /jobs với job_id để gắn vào series")
            self._write_job(job)
        return self._public(job)

    def delete(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise ApiError(404, "not_found", f"Job {job_id} không tồn tại")
            if job["status"] in ("queued", "running"):
                raise ApiError(409, "conflict", "Phải cancel job trước khi xóa")
        shutil.rmtree(self.jobs_root / job_id, ignore_errors=True)
        with self._lock:
            self._jobs.pop(job_id, None)
            self._cancel.pop(job_id, None)

    # ------------- fairness helpers -------------
    def fairness_view(self, job: dict) -> dict:
        cfg = job["config"]
        ds = job.get("dataset") or {}
        return {
            "images_upload_id": ds.get("images_upload_id") or cfg.get("images_upload_id"),
            "images_hash": ds.get("images_hash"),
            "gt_upload_id": ds.get("gt_upload_id") or cfg.get("gt_upload_id"),
            "gt_hash": ds.get("gt_hash"),
            "classes": cfg.get("classes"),
            "skip_missing_gt": cfg.get("skip_missing_gt"),
            "conf_threshold": cfg.get("conf_threshold"),
            "eval_conf": cfg.get("eval_conf"),
            "iou_threshold": cfg.get("iou_threshold"),
            "correction_iou": cfg.get("correction_iou"),
        }

    def load(self, job_id: str) -> dict:
        return self._must(job_id)

    def read_reports(self, job: dict) -> tuple[Optional[dict], list, list, Optional[dict]]:
        return self._read_reports(job)

    def _must(self, job_id: str) -> dict:
        check_id(job_id, "job_id")
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise ApiError(404, "not_found", f"Job {job_id} không tồn tại")
            return job

    def _using_locked(self, upload_ids: set[str], model: Optional[str]) -> list[str]:
        found = []
        for job in self._jobs.values():
            if job["status"] not in ("queued", "running"):
                continue
            config = job["config"]
            hit = model is not None and job.get("model") == model
            if upload_ids and (
                config.get("images_upload_id") in upload_ids or config.get("gt_upload_id") in upload_ids
            ):
                hit = True
            if hit:
                found.append(job["job_id"])
        return sorted(set(found))


    def _list_row(self, job: dict) -> dict:
        return {
            "job_id": job["job_id"], "group_id": job["group_id"],
            "model": job["model"], "status": job["status"],
            "created_at": job["created_at"],
            "images_upload_id": job["config"].get("images_upload_id"),
            "gt_upload_id": job["config"].get("gt_upload_id"),
            "classes": job["config"].get("classes"),
            "metrics_brief": job.get("metrics_brief"),
            "series_id": job.get("series_id"), "round": job.get("round"),
            "slot": job.get("slot"), "label": job.get("label"),
            "queue_position": None,
        }

    def _public(self, job: dict) -> dict:
        return {
            "job_id": job["job_id"], "group_id": job["group_id"],
            "model": job["model"], "status": job["status"],
            "progress": job["progress"], "counters": job["counters"],
            "started_at": job.get("started_at"), "finished_at": job.get("finished_at"),
            "config": job["config"],
            "dataset": job.get("dataset"),
            "model_meta": job.get("model_meta"),
            "series_id": job.get("series_id"), "round": job.get("round"),
            "slot": job.get("slot"), "label": job.get("label"),
            "note": job.get("note"),
            "warnings": job.get("warnings") or [],
            "error": job.get("error"),
        }

    def _read_reports(self, job: dict) -> tuple[Optional[dict], list, list, Optional[dict]]:
        """summary/report/error_report: code ghi vào cfg.output_dir (thư mục job).
        class_resolution.json: code ghi vào <stem>_output.
        Fallback sang vị trí còn lại nếu script đổi chỗ ghi.
        """
        root = self.jobs_root / job["job_id"]
        sub = self._output_subdir(job)
        summary = _dict(read_json(root / "summary.json")) or _dict(read_json(sub / "summary.json"))
        if summary is not None:
            ds = job.get("dataset") or {}
            # GT geometry hiện chưa lưu vào dataset — fallback rectangle theo prompt
            summary["gt_geometry"] = ds.get("gt_geometry") or ["rectangle"]
        report = _dict(read_json(root / "report.json")) or _dict(read_json(sub / "report.json"))
        err = _dict(read_json(root / "error_report.json")) or _dict(read_json(sub / "error_report.json"))
        per_image = report.get("per_image") if isinstance(report.get("per_image"), list) else []
        errors = err.get("errors") if isinstance(err.get("errors"), list) else []
        class_resolution = _dict(read_json(sub / "class_resolution.json")) or _dict(
            read_json(root / "class_resolution.json")
        )
        return summary, per_image, errors, class_resolution

    def _output_subdir(self, job: dict) -> Path:
        raw = (job.get("paths") or {}).get("output_subdir")
        if raw:
            return Path(raw)
        return self.jobs_root / job["job_id"] / f"{job.get('model_stem')}_output"

    def _log_path(self, job: dict) -> Optional[Path]:
        raw = (job.get("paths") or {}).get("log")
        if raw and Path(raw).is_file():
            return Path(raw)
        candidate = self.jobs_root / job["job_id"] / f"{job.get('model_stem')}_pipeline.log"
        return candidate if candidate.is_file() else None

    def _restore(self) -> None:
        if not self.jobs_root.is_dir():
            return
        for directory in self.jobs_root.iterdir():
            path = directory / "job.json"
            data = read_json(path)
            if not isinstance(data, dict) or not data.get("job_id") or "config" not in data:
                continue
            data.setdefault("group_id", "")
            data.setdefault("model_stem", Path(str(data.get("model") or "model")).stem)
            data.setdefault("paths", {})
            data.setdefault("warnings", [])
            data.setdefault("metrics_brief", None)
            data.setdefault("counters", {"processed": 0, "failed": 0, "missing_gt": 0})
            data.setdefault("progress", {"done": 0, "total": 0, "percent": 0.0})
            if data.get("status") in ("queued", "running"):
                data["status"] = "failed"
                data["finished_at"] = now_iso()
                data["error"] = {"message": "Server khởi động lại làm gián đoạn job", "traceback": None}
                self._write_job(data)
                log.warning("Job %s marked failed after restart", data["job_id"])
            self._jobs[data["job_id"]] = data
            self._cancel[data["job_id"]] = threading.Event()

    def _write_job(self, job: dict) -> None:
        write_json(self.jobs_root / job["job_id"] / "job.json", job)
        publish_job(job)

    def _loop(self) -> None:
        while True:
            job_id = self._queue.get()
            try:
                self._run(job_id)
            except Exception:
                log.exception("Worker crash job=%s", job_id)
            finally:
                self._queue.task_done()

    def _run(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job["status"] == "cancelled":
                return
            job["status"] = "running"
            job["started_at"] = now_iso()
            self._write_job(job)
            log.info("Job running id=%s", job_id)
            config = dict(job["config"])
            model_path = job["model_path"]
        cancel_event = self._cancel[job_id]
        job_dir = self.jobs_root / job_id
        try:
            images_dir = self.uploads_root / config["images_upload_id"]
            if not images_dir.is_dir():
                raise ApiError(409, "upload_missing", "Thư mục ảnh không còn")
            gt_path = None
            if config.get("gt_upload_id"):
                gt_path = self.uploads_root / config["gt_upload_id"]
                if not gt_path.is_dir():
                    raise ApiError(409, "upload_missing", "Thư mục GT không còn")
                if (gt_path / "gt_yolo").is_dir():
                    gt_path /= "gt_yolo"
            pipeline_config = PipelineConfig(
                model_path=model_path,
                input_path=images_dir,
                output_dir=job_dir,
                gt_path=gt_path,
                gt_skip_missing=config["skip_missing_gt"],
                class_map=config.get("class_map"),
                classes=config.get("classes"),
                framework=config["framework"],
                ann_format="yolo",
                correction_iou=config["correction_iou"],
                conf_threshold=config["conf_threshold"],
                eval_conf=config["eval_conf"],
                iou_threshold=config["iou_threshold"],
                device=config["device"],
            )
            pipe = PreLabelPipeline(pipeline_config)
            with self._lock:
                current = self._jobs[job_id]
                current["model_stem"] = pipe.model_name
                current["paths"] = {
                    "prelabel": str(pipe.prelabel_dir),
                    "preview": str(pipe.preview_dir),
                    "output_subdir": str(pipe.output_dir),
                    "log": str(pipe.log_path),
                    "report_dir": str(pipeline_config.output_dir),
                }
                self._write_job(current)

            pipe.prepare()
            with self._lock:
                current = self._jobs[job_id]
                if str(config.get("device", "")).startswith("cuda") and pipe.device == "cpu":
                    _add_warning(
                        current,
                        "cuda_unavailable_fallback_cpu",
                        "Yêu cầu CUDA nhưng GPU không dùng được, pipeline chạy trên CPU.",
                    )
                    self._write_job(current)

            def progress_cb(done: int, total: int) -> None:
                with self._lock:
                    current = self._jobs[job_id]
                    current["progress"] = {
                        "done": done,
                        "total": total,
                        "percent": round(100.0 * done / total, 1) if total else 0.0,
                    }
                    current["counters"] = _counters(pipe.counters)
                    now = time.monotonic()
                    if now - self._last_disk.get(job_id, 0.0) >= 1.0 or done == total:
                        self._write_job(current)
                        self._last_disk[job_id] = now

            summary = pipe.run(progress_cb=progress_cb, cancel_event=cancel_event)
            with self._lock:
                current = self._jobs[job_id]
                current["status"] = "cancelled" if cancel_event.is_set() else "done"
                current["finished_at"] = now_iso()
                if current["status"] == "done":
                    current["progress"]["percent"] = 100.0
                current["counters"] = _counters(pipe.counters)
                current["metrics_brief"] = {key: summary.get(key) for key in METRIC_KEYS}
                missing = summary.get("missing_classes_in_model") or []
                if missing:
                    _add_warning(
                        current,
                        "classes_not_in_model",
                        "Class không có trong model: " + ", ".join(str(item) for item in missing),
                    )
                self._write_job(current)
                log.info("Job %s status=%s mAP=%s", job_id, current["status"], summary.get("mAP"))
        except Exception as exc:
            tb = traceback.format_exc()
            log.error("Job %s failed: %s\n%s", job_id, exc, tb)
            with self._lock:
                current = self._jobs[job_id]
                current["status"] = "failed"
                current["finished_at"] = now_iso()
                current["error"] = {"message": str(exc), "traceback": tb}
                self._write_job(current)

    def _snapshot_dataset(self, images_id, gt_id) -> dict:
        out = {}
        if images_id:
            m = self.require_upload(images_id, "images")
            out.update(images_upload_id=images_id, images_name=m.get("name"),
                       images_hash=m.get("content_hash"), images_revision=m.get("revision"))
        if gt_id:
            m = self.require_upload(gt_id, "gt")
            out.update(gt_upload_id=gt_id, gt_name=m.get("name"),
                       gt_hash=m.get("content_hash"), gt_revision=m.get("revision"))
        return out

    def _same_dataset(self, job: dict, dataset: dict) -> bool:
        ds = job.get("dataset") or {}
        return (ds.get("images_hash") == dataset.get("images_hash")
                and ds.get("gt_hash") == dataset.get("gt_hash")
                and (job["config"].get("classes") or []) == (dataset.get("classes") or job["config"].get("classes") or []))

    def _dataset_diff(self, job: dict, dataset: dict) -> list:
        ds = job.get("dataset") or {}
        diffs = []
        for key in ("images_hash", "gt_hash"):
            if ds.get(key) != dataset.get(key):
                diffs.append({"field": key, "values": {job["job_id"]: ds.get(key),
                                                      "series": dataset.get(key)}})
        return diffs

    def group_job_ids(self, group_id: str) -> list[str]:
        with self._lock:
            return [j["job_id"] for j in self._jobs.values()
                    if j.get("group_id") == group_id]

    def _require_series(self, sid: str) -> dict:
        if not self.series:
            raise ApiError(409, "conflict", "Series chưa được khởi tạo")
        return self.series.get(sid)

    def _dataset_from_series(self, s: dict) -> dict:
        ds = dict(s["dataset"])
        # snapshot hiện tại của upload phải khớp
        images = self.require_upload(ds["images_upload_id"], "images")
        gt = self.require_upload(ds["gt_upload_id"], "gt")
        for key, cur in (("images", images), ("gt", gt)):
            if (ds[f"{key}_hash"] != cur.get("content_hash")
                    or ds[f"{key}_revision"] != cur.get("revision")):
                raise ApiError(409, "dataset_changed",
                    "Upload đã đổi nội dung so với snapshot series. Tạo series mới.")
        return ds

    def _config_from_series(self, s: dict, body) -> dict:
        cfg = dict(s["config"])
        # body gửi field khác series -> 409 series_config_conflict + diff
        overrides = _body_overrides(body, explicit_only=True)
        diff = []
        for key in ("classes", "skip_missing_gt", "conf_threshold",
                    "eval_conf", "iou_threshold", "correction_iou", "device"):
            req = overrides.get(key)
            cur = cfg.get(key)
            if req is None:
                continue
            if key == "classes":
                req_cmp = frozenset(str(x).strip().lower() for x in (req or []))
                cur_cmp = frozenset(str(x).strip().lower() for x in (cur or []))
                if req_cmp != cur_cmp:
                    diff.append({"field": key,
                                 "values": {"body": req, "series": cur}})
            elif req != cur:
                diff.append({"field": key, "values": {"body": req, "series": cur}})
        # dataset body không được khác series
        if overrides.get("images_upload_id") and \
                overrides["images_upload_id"] != s["dataset"]["images_upload_id"]:
            diff.append({"field": "images_upload_id",
                         "values": {"body": overrides["images_upload_id"],
                                    "series": s["dataset"]["images_upload_id"]}})
        if overrides.get("gt_upload_id") and \
                overrides["gt_upload_id"] != s["dataset"]["gt_upload_id"]:
            diff.append({"field": "gt_upload_id",
                         "values": {"body": overrides["gt_upload_id"],
                                    "series": s["dataset"]["gt_upload_id"]}})
        if diff:
            raise ApiError(409, "series_config_conflict",
                           "Body khác cấu hình series", diff=diff)
        cfg["images_upload_id"] = s["dataset"]["images_upload_id"]
        cfg["gt_upload_id"] = s["dataset"]["gt_upload_id"]
        return cfg


def _counters(raw: dict) -> dict:
    return {
        "processed": int(raw.get("processed", 0)),
        "failed": int(raw.get("failed", 0)),
        "missing_gt": int(raw.get("missing_gt", 0)),
    }


def _add_warning(job: dict, code: str, message: str) -> None:
    warnings = job.setdefault("warnings", [])
    if any(item.get("code") == code for item in warnings):
        return
    warnings.append(warning(code, message))


def _dict(value: Any) -> Optional[dict]:
    return value if isinstance(value, dict) else None


def _files(directory: Optional[Path], suffixes: set[str]) -> list[Path]:
    if directory is None or not directory.is_dir():
        return []
    return sorted(
        path for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in suffixes
        and not any(part.startswith(".") for part in path.relative_to(directory).parts)
    )


def _compare_images(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        path for path in directory.iterdir()
        if path.is_file() and "_compare" in path.stem and path.suffix.lower() in IMAGE_EXTS
    )

def _body_overrides(body: "JobCreateRequest", explicit_only: bool = False) -> dict:
    """Các field cấu hình có mặt trong body (bỏ models/series/from_job_id/label)."""
    values = {
        "images_upload_id": body.images_upload_id,
        "gt_upload_id": body.gt_upload_id,
        "classes": body.classes,
        "class_map": body.class_map,
        "skip_missing_gt": body.skip_missing_gt,
        "conf_threshold": body.conf_threshold,
        "eval_conf": body.eval_conf,
        "iou_threshold": body.iou_threshold,
        "correction_iou": body.correction_iou,
        "device": body.device,
        "framework": body.framework,
    }
    return {key: value for key, value in values.items()
            if not explicit_only or key in body.model_fields_set}
