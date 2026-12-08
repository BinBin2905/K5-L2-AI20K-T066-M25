from typing import Any

from api.core import ApiError, sanitize_json
from api.services.job_service import JobService

COMPARE_CONFIG_FIELDS = [
    "images_upload_id",
    "gt_upload_id",
    "ann_format",
    "conf_threshold",
    "iou_threshold",
    "correction_iou",
    "gt_geometry",
    "skip_missing_gt",
    "class_map",
]

DELTA_METRICS = ["mAP", "mAP_50", "mAP_75", "latency_ms", "correction_rate"]


class CompareService:
    """Compares metrics across multiple completed evaluation jobs."""

    def __init__(self, job_service: JobService) -> None:
        self.job_service = job_service

    def compare_jobs(self, job_ids: list[str]) -> dict[str, Any]:
        if len(job_ids) < 2:
            raise ApiError(422, "invalid_params", "Cần ít nhất 2 job_id để so sánh")

        jobs_data: list[dict[str, Any]] = []
        summaries: list[dict[str, Any]] = []

        for jid in job_ids:
            job = self.job_service.get_job(jid)
            if job["status"] != "done":
                raise ApiError(
                    409,
                    "job_not_done",
                    f"Job {jid} đang ở trạng thái {job['status']}, cần trạng thái done để so sánh",
                )
            res = self.job_service.get_job_result(jid)
            jobs_data.append(job)
            summaries.append(res["summary"])

        base_cfg = jobs_data[0]["config"]
        diff_fields: list[str] = []
        for field in COMPARE_CONFIG_FIELDS:
            base_val = base_cfg.get(field)
            for other_job in jobs_data[1:]:
                if other_job["config"].get(field) != base_val:
                    if field not in diff_fields:
                        diff_fields.append(field)

        if diff_fields:
            raise ApiError(
                409,
                "unfair_compare",
                f"Không thể so sánh công bằng vì khác cấu hình ở các trường: {', '.join(diff_fields)}",
                diff_fields=diff_fields,
            )

        all_classes: set[str] = set()
        for s in summaries:
            ap_cls = s.get("AP_per_class") or {}
            all_classes.update(ap_cls.keys())
        sorted_classes = sorted(all_classes)

        compared_jobs: list[dict[str, Any]] = []
        for job, s in zip(jobs_data, summaries):
            latency_ms = s.get("latency_ms")
            fps = round(1000.0 / latency_ms, 2) if latency_ms and latency_ms > 0 else None
            raw_ap = s.get("AP_per_class") or {}
            aligned_ap = {cls_name: raw_ap.get(cls_name, None) for cls_name in sorted_classes}

            compared_jobs.append({
                "job_id": job["job_id"],
                "model": job["model"],
                "mAP": s.get("mAP"),
                "mAP_50": s.get("mAP_50"),
                "mAP_75": s.get("mAP_75"),
                "latency_ms": latency_ms,
                "fps": fps,
                "correction_rate": s.get("correction_rate"),
                "total_time_sec": s.get("total_time_sec"),
                "AP_per_class": aligned_ap,
            })

        base_item = compared_jobs[0]
        delta: dict[str, dict[str, float | None]] = {}
        for item in compared_jobs[1:]:
            d: dict[str, float | None] = {}
            for m in DELTA_METRICS:
                v_cur = item.get(m)
                v_base = base_item.get(m)
                if v_cur is not None and v_base is not None:
                    d[m] = round(v_cur - v_base, 4)
                else:
                    d[m] = None
            delta[item["job_id"]] = d

        return sanitize_json({"jobs": compared_jobs, "delta": delta})
