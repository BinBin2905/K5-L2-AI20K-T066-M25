import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any

from api.core import ApiError, Settings
from api.services.job_service import JobService
from api.services.upload_service import UploadService


class PreviewService:
    """Runs preview_gt.py to generate side-by-side GT vs Prelabel comparison images."""

    def __init__(
        self,
        settings: Settings,
        logger: logging.Logger,
        job_service: JobService,
        upload_service: UploadService,
    ) -> None:
        self.settings = settings
        self.logger = logger
        self.job_service = job_service
        self.upload_service = upload_service

    def generate_preview_compare(
        self, job_id: str, class_names: dict[str, str] | None = None
    ) -> dict[str, Any]:
        job = self.job_service.get_job(job_id)
        cfg = job["config"]

        ann_format = (cfg.get("ann_format") or "").lower()
        gt_upload_id = cfg.get("gt_upload_id")
        images_upload_id = cfg.get("images_upload_id")

        if ann_format not in ("supervisely", "datasetninja") or not gt_upload_id:
            raise ApiError(
                400,
                "invalid_preview_config",
                "preview-compare chỉ hỗ trợ job có GT dạng supervisely hoặc datasetninja",
            )

        images_dir = self.upload_service.upload_dir(images_upload_id)
        gt_dir = self.upload_service.upload_dir(gt_upload_id)
        if not images_dir.exists() or not gt_dir.exists():
            raise ApiError(
                409,
                "upload_missing",
                "Thư mục upload ảnh hoặc GT của job đã bị xóa",
            )

        job_dir = self.settings.jobs_dir / job_id
        stem = Path(cfg["model_resolved"]).stem
        prelabel_dir = job_dir / f"{stem}_prelabel"
        output_dir = job_dir / "preview_compare"
        output_dir.mkdir(parents=True, exist_ok=True)

        script_path = self.settings.script_dir / "preview_gt.py"
        cmd = [
            sys.executable,
            str(script_path),
            "--gt",
            str(gt_dir),
            "--images",
            str(images_dir),
            "--output",
            str(output_dir),
            "--preview-with-prelabel",
            "--prelabel",
            str(prelabel_dir),
        ]

        if class_names is not None:
            cn_file = job_dir / "class_names.json"
            cn_file.write_text(json.dumps(class_names, ensure_ascii=False, indent=2), encoding="utf-8")
            cmd.extend(["--class-names", str(cn_file)])

        self.logger.info("Running preview_gt.py for job %s", job_id)
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ApiError(500, "preview_failed", "preview_gt.py vượt quá thời gian 600s") from exc

        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "Unknown preview_gt error")[-200:]
            self.logger.error("preview_gt.py failed for job %s: %s", job_id, proc.stderr)
            raise ApiError(500, "preview_failed", err_tail)

        return self.job_service.get_job_images(job_id, kind="compare", offset=0, limit=50)
