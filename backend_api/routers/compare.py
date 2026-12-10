# backend_api/routers/compare.py
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from backend_api.core import get_services, ApiError

router = APIRouter()


@router.get("/compare")
def compare(
    job_ids: Optional[str] = Query(None),
    group_id: Optional[str] = Query(None),
    series_id: Optional[str] = Query(None),
    rounds: Optional[str] = Query(None),
    baseline: Optional[str] = Query(None, pattern="^(first|previous)$"),
    # Đổi tên thành export_format, nhưng dùng alias="format" để URL vẫn nhận ?format=csv
    export_format: str = Query("json", alias="format", pattern="^(json|csv)$"),
    svc=Depends(get_services),
):
    # Kiểm tra chỉ truyền đúng 1 trong 3 mode
    modes = sum(1 for x in (job_ids, group_id, series_id) if x)
    if modes != 1:
        raise ApiError(400, "invalid_request",
                       "Cần đúng một trong job_ids/group_id/series_id")
    
    ids = [s.strip() for s in (job_ids or "").split(",") if s.strip()] or None
    rlist = [int(s) for s in (rounds or "").split(",") if s.strip()] or None
    
    # Gọi service xử lý
    result = svc.compare.compare(ids, group_id, series_id, baseline, rlist)
    
    # Xử lý trả về CSV nếu có
    if export_format == "csv":
        body = svc.compare.to_csv(result, series_id)
        fname = f"series_{series_id or 'jobs'}.csv"
        return Response(
            content=body, 
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )
    
    # Mặc định trả về JSON
    return result