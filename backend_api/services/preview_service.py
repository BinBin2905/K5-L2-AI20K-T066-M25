from backend_api.core import ApiError, Settings, write_json
from backend_api.services.sandbox_client import sandbox
from backend_api.services.job_service import IMAGE_EXTS, JobService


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
        sandbox.preview(job_id)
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
