"""Contract and failure cases at the API/worker boundary."""
import os
import subprocess
import sys
from threading import Event
from typing import get_args

import httpx
import pytest
from fastapi.testclient import TestClient

import worker_api
from backend_api.core import ApiError
from backend_api.schemas.jobs import Framework
from backend_api.services.sandbox_client import sandbox


def test_backend_starts_without_ai_imports(tmp_path):
    code = """
import sys
class NoEngine:
    def find_spec(self, name, path, target=None):
        if name.split('.')[0] in {'torch','cv2','numpy','gt_loader','pipeline','runners','script'}:
            raise AssertionError(name)
sys.meta_path.insert(0, NoEngine())
from backend_api.main import app
assert '/jobs' in app.openapi()['paths']
"""
    subprocess.run([sys.executable, "-c", code], env={**os.environ, "WORKSPACE": str(tmp_path)}, check=True)


def test_framework_contract():
    assert set(get_args(Framework)) == {r["id"] for r in sandbox.profiles()}


def test_offline_is_not_an_invalid_checkpoint(monkeypatch):
    def offline(request):
        raise httpx.ConnectError("unavailable", request=request)

    with httpx.Client(transport=httpx.MockTransport(offline), base_url="http://sandbox") as client:
        monkeypatch.setattr(sandbox, "http", client)
        with pytest.raises(ApiError) as exc:
            sandbox.names("custom", "sample.pt")
        assert exc.value.status == 503
        assert exc.value.payload["error"] == "sandbox_unavailable"


def test_private_routes_and_workspace_bounds():
    with TestClient(worker_api.app) as anonymous:
        assert anonymous.get("/runners").status_code == 403
    assert sandbox.http.get("/runners", headers={"Origin": "http://localhost"}).status_code == 403
    assert sandbox.http.post("/models/inspect", json={
        "name": "../other.pt", "framework": "custom", "uploaded": True,
    }).status_code == 422
    assert sandbox.http.post("/convert", json={
        "source": "../models", "images_id": None, "classes_file": None,
        "output_id": "a"*12, "format": "yolo", "geometry": [],
    }).status_code == 422


def test_busy_worker_and_cancel_are_job_scoped(monkeypatch):
    job = worker_api.Execution("a"*12, None)
    monkeypatch.setattr(worker_api, "active", job)
    assert sandbox.http.post("/jobs/" + "b"*12).status_code == 409
    assert sandbox.http.post("/jobs/" + "b"*12 + "/cancel").status_code == 404
    assert not job.cancel.is_set()
    assert sandbox.http.post("/jobs/" + job.id + "/cancel").is_success
    assert job.cancel.is_set()


def test_cancel_sent_once_even_when_prepare_is_slow(monkeypatch):
    cancel = Event()
    cancel.set()
    replies = iter([{"state":"prepare"}, {"state":"cancelled", "done":0, "total":10, "counters":{}}])
    calls = []

    def exchange(path, data=None):
        calls.append(path)
        return next(replies) if data is None else {}

    monkeypatch.setattr(sandbox, "request", exchange)
    assert sandbox.run("a"*12, cancel, lambda _: None, lambda *_: None) == "cancelled"
    assert sum(path.endswith("/cancel") for path in calls) == 1


def test_invalid_compare_rounds():
    from backend_api.routers.compare import compare

    with pytest.raises(ApiError) as exc:
        compare(series_id="a"*12, rounds="1,bad", job_ids=None, group_id=None)
    assert exc.value.status == 400
