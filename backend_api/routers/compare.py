from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from backend_api.services.qwen import analyze
from backend_api.core import get_services, ApiError

router = APIRouter()


@router.get("/compare")
def compare(
    job_ids: Optional[str] = Query(None),
    group_id: Optional[str] = Query(None),
    series_id: Optional[str] = Query(None),
    rounds: Optional[str] = Query(None),
    baseline: Optional[str] = Query(None, pattern="^(first|previous)$"),
    export_format: str = Query("json", alias="format", pattern="^(json|csv)$"),
    svc=Depends(get_services),
):
    ids = [s.strip() for s in (job_ids or "").split(",") if s.strip()] or None
    try:
        rlist = [int(s) for s in (rounds or "").split(",") if s.strip()] or None
    except ValueError as exc:
        raise ApiError(400, "invalid_request", "rounds cần các số nguyên cách nhau bằng dấu phẩy") from exc
    result = svc.compare.compare(ids, group_id, series_id, baseline, rlist)

    if export_format == "csv":
        body = svc.compare.to_csv(result, series_id)
        fname = f"series_{series_id or 'jobs'}.csv"
        return Response(
            content=body,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    return result


@router.post("/compare/analysis")
def analysis(baseline_id: str, candidate_id: str, svc=Depends(get_services)):
    if baseline_id == candidate_id:
        raise ApiError(400, "same_job", "Chọn hai job khác nhau.")
    base, candidate = svc.compare.compare(job_ids=[baseline_id, candidate_id])["jobs"]
    return analyze(base["summary"], candidate["summary"])
