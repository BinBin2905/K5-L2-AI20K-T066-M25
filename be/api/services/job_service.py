import json
import logging
import os
import queue
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

from api.core import (
    VALID_IMAGE_EXTS,
    WHITELISTED_MODELS,
    ApiError,
    Settings,
    check_id,
    new_id,
    now_iso,
    safe_resolve,
    sanitize_json,
)
from api.schemas import JobCreateRequest
from api.services.upload_service import UploadService

_DEFAULT_SCRIPT_DIR = Path(
    os.getenv("SCRIPT_DIR", str(Path(__file__).resolve().parent.parent.parent / "script"))
).resolve()
if str(_DEFAULT_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_DEFAULT_SCRIPT_DIR))

from config import PipelineConfig  # type: ignore[import-not-found]  # noqa: E402
from pipeline import PreLabelPipeline  # type: ignore[import-not-found]  # noqa: E402


class JobService:
    """Manages evaluation jobs, sequential GPU worker queue, status persistence, and results."""

    def __init__(self, settings: Settings, logger: logging.Logger, upload_service: UploadService) -> None:
        self.settings = settings
        self.logger = logger
        self.upload_service = upload_service
        self._lock = threading.RLock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._cancel_events: dict[str, threading.Event] = {}
        self._queue: queue.Queue[str] = queue.Queue()

        self._load_existing_jobs()
        self._worker = threading.Thread(target=self._worker_loop, name="job-worker", daemon=True)
        self._worker.start()

    def _job_dir(self, job_id: str) -> Path:
        return self.settings.jobs_dir / job_id

    def _job_meta_path(self, job_id: str) -> Path:
        return self._job_dir(job_id) / "job.json"

    def _save_job(self, job: dict[str, Any]) -> None:
        job_dir = self._job_dir(job["job_id"])
        job_dir.mkdir(parents=True, exist_ok=True)
        self._job_meta_path(job["job_id"]).write_text(
            json.dumps(sanitize_json(job), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _load_existing_jobs(self) -> None:
        if not self.settings.jobs_dir.exists():
            return
        for jp in self.settings.jobs_dir.glob("*/job.json"):
            try:
                job = json.loads(jp.read_text(encoding="utf-8"))
                if job.get("status") in ("queued", "running"):
                    job["status"] = "failed"
                    job["finished_at"] = now_iso()
                    job["error"] = {
                        "message": "Server restarted while job was in progress",
                        "traceback": None,
                    }
                    self._save_job(job)
                self._jobs[job["job_id"]] = job
            except Exception as exc:
                self.logger.warning("Không thể đọc %s: %s", jp, exc)

    def list_available_models(self) -> list[str]:
        found = sorted(
            p.name for p in self.settings.models_dir.glob("*.pt")
            if p.is_file()
        )
        prelabel_models = self.settings.project_root.parent / "yolo26m_prelabel"
        bundled_model = prelabel_models / "yolo26m.pt"
        if bundled_model.is_file():
            found.append(bundled_model.name)
        whitelist = sorted(f"{m}.pt" for m in WHITELISTED_MODELS)
        return sorted(set(found) | set(whitelist))

    def _resolve_model(self, model_name: str) -> str:
        name = model_name.strip()
        stem = Path(name).stem.lower()

        def _model_not_found() -> ApiError:
            return ApiError(
                400,
                "model_not_found",
                f"Model không được hỗ trợ hoặc không tìm thấy: {model_name}",
                available_models=self.list_available_models(),
            )

        if (
            not name
            or "/" in name
            or "\\" in name
            or ":" in name
            or name.startswith(".")
            or (Path(name).suffix and Path(name).suffix.lower() != ".pt")
        ):
            raise _model_not_found()

        model_filename = name if Path(name).suffix.lower() == ".pt" else f"{name}.pt"
        stem = Path(model_filename).stem.lower()
        model_path = self.settings.models_dir / model_filename
        models_root = self.settings.models_dir.resolve()
        resolved_model_path = model_path.resolve()
        if resolved_model_path.is_relative_to(models_root) and resolved_model_path.is_file():
            return str(resolved_model_path)

        bundled_path = self.settings.project_root.parent / "yolo26m_prelabel" / "yolo26m.pt"
        if model_filename.lower() == "yolo26m.pt" and bundled_path.is_file():
            return str(bundled_path.resolve())

        if not self.settings.allow_any_model and stem not in WHITELISTED_MODELS:
            raise _model_not_found()

        return model_filename

    def jobs_using(self, upload_id: str) -> list[str]:
        with self._lock:
            result = []
            for jid, job in self._jobs.items():
                if job.get("status") in ("queued", "running"):
                    cfg = job.get("config", {})
                    if cfg.get("images_upload_id") == upload_id or cfg.get("gt_upload_id") == upload_id:
                        result.append(jid)
            return result

    def create_jobs(self, req: JobCreateRequest) -> dict[str, Any]:
        # Validate images_upload_id
        img_meta = self.upload_service.get_meta(req.images_upload_id)
        if img_meta["kind"] != "images":
            raise ApiError(400, "invalid_upload_kind", "images_upload_id phải là upload kind=images")

        # Validate gt_upload_id if provided
        gt_dir: Path | None = None
        gt_path_for_engine: Path | None = None
        ann_format = req.ann_format
        initial_warnings: list[str] = []

        if req.gt_upload_id is not None:
            gt_meta = self.upload_service.get_meta(req.gt_upload_id)
            if gt_meta["kind"] != "gt":
                raise ApiError(400, "invalid_upload_kind", "gt_upload_id phải là upload kind=gt")
            gt_dir = self.upload_service.upload_dir(req.gt_upload_id)
            if ann_format is None:
                ann_format = "yolo"
                initial_warnings.append("missing_ann_format_default_yolo")
                self.logger.warning("Thiếu ann_format khi có GT, mặc định dùng 'yolo'")

            if ann_format == "coco":
                json_files = [p for p in gt_dir.rglob("*.json") if p.is_file()]
                if len(json_files) != 1:
                    raise ApiError(
                        400,
                        "invalid_coco_gt",
                        f"Định dạng coco yêu cầu đúng 1 file .json trong GT, tìm thấy {len(json_files)}",
                    )
                gt_path_for_engine = json_files[0]
            else:
                gt_path_for_engine = gt_dir
        else:
            if ann_format is None:
                ann_format = "yolo"
            initial_warnings.append("no_gt")

        # Validate all models before queuing any job
        resolved_models: list[tuple[str, str]] = []
        for m in req.models:
            resolved_models.append((m, self._resolve_model(m)))

        group_id = new_id()
        created_jobs: list[dict[str, str]] = []

        for model_input, model_resolved in resolved_models:
            job_id = new_id()
            job_dir = self._job_dir(job_id)
            job_dir.mkdir(parents=True, exist_ok=True)

            class_map_path: str | None = None
            if req.class_map is not None:
                cm_file = job_dir / "class_map.json"
                cm_file.write_text(json.dumps(req.class_map, ensure_ascii=False, indent=2), encoding="utf-8")
                class_map_path = str(cm_file)

            config_dict = {
                "model": model_input,
                "model_resolved": model_resolved,
                "images_upload_id": req.images_upload_id,
                "gt_upload_id": req.gt_upload_id,
                "gt_path": str(gt_path_for_engine) if gt_path_for_engine else None,
                "ann_format": ann_format,
                "gt_geometry": req.gt_geometry,
                "class_map": req.class_map,
                "class_map_path": class_map_path,
                "skip_missing_gt": bool(req.skip_missing_gt),
                "conf_threshold": req.conf_threshold,
                "iou_threshold": req.iou_threshold,
                "correction_iou": req.correction_iou,
                "device": req.device,
                "framework": req.framework,
            }

            job = {
                "job_id": job_id,
                "group_id": group_id,
                "model": model_input,
                "status": "queued",
                "progress": {"done": 0, "total": 0, "percent": 0.0},
                "counters": {"processed": 0, "failed": 0, "missing_gt": 0},
                "created_at": now_iso(),
                "started_at": None,
                "finished_at": None,
                "config": config_dict,
                "warnings": list(initial_warnings),
                "error": None,
            }

            with self._lock:
                self._jobs[job_id] = job
                self._cancel_events[job_id] = threading.Event()
                self._save_job(job)

            self.logger.info("Job %s queued (group=%s, model=%s)", job_id, group_id, model_input)
            self._queue.put(job_id)
            created_jobs.append({"job_id": job_id, "model": model_input, "status": "queued"})

        return {"group_id": group_id, "jobs": created_jobs}

    def _worker_loop(self) -> None:
        while True:
            job_id = self._queue.get()
            try:
                self._run_single_job(job_id)
            except Exception as exc:
                self.logger.exception("Lỗi không mong muốn trong worker cho job %s: %s", job_id, exc)
            finally:
                self._queue.task_done()

    def _run_single_job(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job["status"] == "cancelled":
                return
            cancel_event = self._cancel_events.setdefault(job_id, threading.Event())
            job["status"] = "running"
            job["started_at"] = now_iso()
            self._save_job(job)

        self.logger.info("Job %s running (model=%s)", job_id, job["model"])
        cfg = job["config"]
        images_dir = self.upload_service.upload_dir(cfg["images_upload_id"])
        job_dir = self._job_dir(job_id)

        pipeline_cfg = PipelineConfig(
            model=cfg["model_resolved"],
            images_dir=str(images_dir),
            output_dir=str(job_dir),
            gt_path=cfg["gt_path"],
            ann_format=cfg["ann_format"],
            gt_geometry=cfg["gt_geometry"],
            class_map_path=cfg["class_map_path"],
            skip_missing_gt=cfg["skip_missing_gt"],
            framework=cfg["framework"],
            conf_threshold=cfg["conf_threshold"],
            iou_threshold=cfg["iou_threshold"],
            correction_iou=cfg["correction_iou"],
            device=cfg["device"],
        )

        last_disk_write = time.monotonic()

        def _progress_cb(done: int, total: int) -> None:
            nonlocal last_disk_write
            percent = round((done / total) * 100.0, 2) if total > 0 else 100.0
            with self._lock:
                job["progress"] = {"done": done, "total": total, "percent": percent}
                job["counters"] = dict(pipeline.counters)
                now_m = time.monotonic()
                if done == total or (now_m - last_disk_write) >= 1.0:
                    self._save_job(job)
                    last_disk_write = now_m

        try:
            pipeline = PreLabelPipeline(pipeline_cfg)
            pipeline.run(progress_cb=_progress_cb, cancel_event=cancel_event)

            with self._lock:
                for w in pipeline.warnings:
                    if w not in job["warnings"]:
                        job["warnings"].append(w)
                job["counters"] = dict(pipeline.counters)
                job["finished_at"] = now_iso()
                if cancel_event.is_set():
                    job["status"] = "cancelled"
                    self.logger.info("Job %s cancelled", job_id)
                else:
                    job["status"] = "done"
                    if job["progress"]["total"] > 0:
                        job["progress"]["done"] = job["progress"]["total"]
                        job["progress"]["percent"] = 100.0
                    self.logger.info("Job %s done", job_id)
                self._save_job(job)

        except Exception as exc:
            tb = traceback.format_exc()
            self.logger.error("Job %s failed: %s\n%s", job_id, exc, tb)
            with self._lock:
                job["status"] = "failed"
                job["finished_at"] = now_iso()
                job["error"] = {"message": str(exc), "traceback": tb}
                self._save_job(job)

    def get_job(self, job_id: str) -> dict[str, Any]:
        check_id(job_id)
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise ApiError(404, "not_found", f"Không tìm thấy job: {job_id}")
            return json.loads(json.dumps(sanitize_json(job)))

    def _model_stem(self, job: dict[str, Any]) -> str:
        return Path(job["config"]["model_resolved"]).stem

    def _read_summary(self, job: dict[str, Any]) -> dict[str, Any] | None:
        stem = self._model_stem(job)
        summary_file = self._job_dir(job["job_id"]) / f"{stem}_output" / "summary.json"
        if not summary_file.exists():
            return None
        return sanitize_json(json.loads(summary_file.read_text(encoding="utf-8")))

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            jobs_copy = [dict(j) for j in self._jobs.values()]
        jobs_copy.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        items = []
        for j in jobs_copy:
            m_ap = None
            if j["status"] in ("done", "cancelled"):
                summary = self._read_summary(j)
                if summary:
                    m_ap = summary.get("mAP")
            items.append({
                "job_id": j["job_id"],
                "group_id": j["group_id"],
                "model": j["model"],
                "status": j["status"],
                "created_at": j["created_at"],
                "mAP": m_ap,
            })
        return items

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        check_id(job_id)
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise ApiError(404, "not_found", f"Không tìm thấy job: {job_id}")
            status = job["status"]
            if status in ("done", "failed", "cancelled"):
                raise ApiError(409, "invalid_state", f"Job đã kết thúc với trạng thái {status}, không thể hủy")
            if status == "queued":
                job["status"] = "cancelled"
                job["finished_at"] = now_iso()
                self._save_job(job)
                self.logger.info("Job %s cancelled while queued", job_id)
            elif status == "running":
                ev = self._cancel_events.get(job_id)
                if ev:
                    ev.set()
                self.logger.info("Cancellation requested for running job %s", job_id)
            return {"job_id": job_id, "status": job["status"]}

    def get_job_result(self, job_id: str) -> dict[str, Any]:
        job = self.get_job(job_id)
        if job["status"] not in ("done", "cancelled"):
            raise ApiError(409, "job_not_finished", f"Job đang ở trạng thái {job['status']}, chưa có kết quả")
        stem = self._model_stem(job)
        out_dir = self._job_dir(job_id) / f"{stem}_output"
        summary_file = out_dir / "summary.json"
        report_file = out_dir / "report.json"
        err_file = out_dir / "error_report.json"

        if not summary_file.exists():
            raise ApiError(409, "no_result_data", "Job bị hủy trước khi tạo kết quả")

        summary = json.loads(summary_file.read_text(encoding="utf-8"))
        report = json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else {}
        errors = json.loads(err_file.read_text(encoding="utf-8")) if err_file.exists() else {}

        return sanitize_json({
            "summary": summary,
            "report": report,
            "errors": errors,
        })

    def get_job_logs(self, job_id: str, tail: int = 200) -> dict[str, list[str]]:
        job = self.get_job(job_id)
        stem = self._model_stem(job)
        log_file = self._job_dir(job_id) / f"{stem}_pipeline.log"
        if not log_file.exists():
            return {"lines": []}
        lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        if tail > 0:
            lines = lines[-tail:]
        return {"lines": lines}

    def get_job_images(self, job_id: str, kind: str, offset: int = 0, limit: int = 50) -> dict[str, Any]:
        job = self.get_job(job_id)
        stem = self._model_stem(job)
        job_dir = self._job_dir(job_id)

        if kind == "preview":
            target_dir = job_dir / f"{stem}_prelabel_preview"
            if not target_dir.exists():
                target_dir = job_dir / f"{stem}_preview_label"
            valid_exts = VALID_IMAGE_EXTS
        elif kind == "prelabel":
            target_dir = job_dir / f"{stem}_prelabel"
            valid_exts = {".txt"}
        elif kind == "compare":
            target_dir = job_dir / "preview_compare"
            valid_exts = VALID_IMAGE_EXTS
        else:
            raise ApiError(422, "invalid_params", f"kind không hợp lệ: {kind}")

        if not target_dir.exists():
            return {"total": 0, "items": []}

        files = sorted(
            p for p in target_dir.rglob("*") if p.is_file() and p.suffix.lower() in valid_exts
        )
        total = len(files)
        sliced = files[offset : offset + limit]
        items = []
        for fp in sliced:
            rel = fp.relative_to(job_dir).as_posix()
            items.append({
                "name": fp.relative_to(target_dir).as_posix(),
                "url": f"/jobs/{job_id}/files/{rel}",
            })
        return {"total": total, "items": items}

    def get_job_file_path(self, job_id: str, rel_path: str) -> Path:
        self.get_job(job_id)
        target = safe_resolve(self._job_dir(job_id), rel_path)
        if not target.is_file():
            raise ApiError(404, "not_found", f"Không tìm thấy file: {rel_path}")
        return target
