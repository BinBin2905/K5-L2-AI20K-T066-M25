from fastapi import APIRouter, Query, Request

from api.core import ApiError

router = APIRouter(tags=["compare"])


@router.get("/compare")
def compare_jobs(
    request: Request,
    job_ids: str = Query(..., description="Comma-separated job IDs"),
):
    ids = [j.strip() for j in job_ids.split(",") if j.strip()]
    if len(ids) < 2:
        raise ApiError(422, "invalid_params", "Cần ít nhất 2 job_id để so sánh")
    svc = request.app.state.compare_service
    return svc.compare_jobs(ids)
