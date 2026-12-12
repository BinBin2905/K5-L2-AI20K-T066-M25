# PreviewService: subprocess script/preview_gt.py, không nhận body.
from __future__ import annotations

import logging
import subprocess
import sys

from backend_api.core import ApiError, Settings, kill_process_tree, write_json
from backend_api.services.job_service import IMAGE_EXTS, JobService

log = logging.getLogger(__name__)


class PreviewService:
    def __init__(self, settings: Settings, jobs: JobService) -> None:
        self.settings = settings
        self.jobs = jobs

    def run(self, job_id: str) -> dict:
        job = self.jobs.load(job_id)
        if job["status"] not in ("done",):
            raise ApiError(409, "job_not_done",f"Job {job_id} status={job['status']}, chưa done")
        self.jobs.result(job_id)
        config = job["config"]
        if not config.get("gt_upload_id"):
            raise ApiError(400, "no_gt", "Job không có gt_upload_id")
        images_dir = self.settings.uploads_root / config["images_upload_id"]
        gt_dir = self.settings.uploads_root / config["gt_upload_id"]
        if not images_dir.is_dir() or not gt_dir.is_dir():
            raise ApiError(409, "upload_missing", "Thư mục upload không còn")
        if (gt_dir / "gt_yolo").is_dir():
            gt_dir /= "gt_yolo"
        _summary, _per_image, _errors, class_resolution = self.jobs.read_reports(job)
        if not class_resolution or not isinstance(class_resolution.get("model_classes"), dict):
            raise ApiError(409, "conflict", "Job chưa có class_resolution.model_classes")
        prelabel = (job.get("paths") or {}).get("prelabel")
        if not prelabel:
            raise ApiError(409, "conflict", "Job chưa có thư mục prelabel")
        job_dir = self.settings.jobs_root / job_id
        names_path = job_dir / "class_names.json"
        write_json(names_path, class_resolution.get("output_classes", class_resolution["model_classes"]))
        out_dir = job_dir / "preview_compare"
        out_dir.mkdir(parents=True, exist_ok=True)
        script = self.settings.script_dir / "preview_gt.py"
        if not script.is_file():
            raise ApiError(500, "preview_failed", f"Không tìm thấy {script}")
        cmd = [
            sys.executable,
            str(script),
            "--gt", str(gt_dir),
            "--images", str(images_dir),
            "--output", str(out_dir),
            "--preview-with-prelabel",
            "--prelabel", str(prelabel),
            "--class-names", str(names_path),
        ]
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, cwd=str(self.settings.script_dir),
            )
        except OSError as exc:
            raise ApiError(500, "preview_failed", f"Không khởi động được preview: {exc}") from exc
        try:
            _out, err = proc.communicate(timeout=600)
        except subprocess.TimeoutExpired:
            kill_process_tree(proc.pid)
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            raise ApiError(500, "preview_failed", "preview_gt.py timeout 600s")
        if proc.returncode != 0:
            tail = (err or "")[-200:] or "preview_gt.py failed"
            log.error("preview_gt failed rc=%s stderr=%s", proc.returncode, tail)
            raise ApiError(500, "preview_failed", tail)
        files = sorted(
            path for path in out_dir.iterdir()
            if path.is_file() and "_compare" in path.stem and path.suffix.lower() in IMAGE_EXTS
        )
        return {
            "total": len(files),
            "items": [
                {"name": path.name, "url": f"/jobs/{job_id}/files/preview_compare/{path.name}"}
                for path in files
            ],
        }
