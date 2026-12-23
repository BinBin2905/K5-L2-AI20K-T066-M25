"""Runner integration regressions. Use real job services and disposable inputs."""
import json
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
import torch

import runners
from config import PipelineConfig
from pipeline import PreLabelPipeline
from metrics import latency_stats
from backend_api.core import ApiError, Settings
from backend_api.schemas.jobs import JobCreateRequest
from backend_api.services import job_service
from backend_api.services.series_service import SeriesService
from backend_api.services.compare_service import CompareService, mapping_warnings
from worker_api import runner_names
from backend_api.routers.models import list_runners, suggest_mapping
from backend_api.routers.series import SeriesCreateRequest


def fake_pipeline(tmp_path, monkeypatch, **kwargs):
    images = tmp_path / "images"
    images.mkdir()
    for i in range(5):
        cv2.imwrite(str(images / f"{i}.jpg"), np.zeros((32, 32, 3), np.uint8))
    cfg = PipelineConfig("demo.pt", images, tmp_path / "out", device="cpu", **kwargs)
    pipe = PreLabelPipeline(cfg)
    rows = torch.tensor([[1., 2., 10., 12., .7, 0.]])
    model = SimpleNamespace(names={0: "person"}, predict=lambda *_: (rows, {"inference": 99999}))
    monkeypatch.setattr(pipe, "_load_model", lambda: setattr(pipe, "model", model))
    pipe.prepare()
    return pipe


def test_no_gt_exports_and_wall_time(tmp_path, monkeypatch):
    pipe = fake_pipeline(tmp_path, monkeypatch)
    summary = pipe.run()
    assert summary["exported_predictions"] == summary["detection_counts"]["num_pred"] == 5
    assert summary["threshold_sweep"] == []
    assert summary["mAP"] is None and summary["detection_counts"]["precision"] is None
    assert summary["latency"]["num_samples"] == 2 and 0 < summary["latency_ms"] < 99999
    report = json.loads((tmp_path / "out/report.json").read_text(encoding="utf8"))
    assert all(row["num_pred"] == 1 for row in report["per_image"])


def test_partial_gt_and_failed_last_image(tmp_path, monkeypatch):
    gt = tmp_path / "gt"
    gt.mkdir()
    (gt / "classes.txt").write_text("person")
    (gt / "0.txt").write_text("0 0.5 0.5 0.5 0.5")
    pipe = fake_pipeline(tmp_path, monkeypatch, gt_path=gt, gt_skip_missing=False)
    pipe.image_paths[-1].write_bytes(b"broken")
    progress = []
    summary = pipe.run(progress_cb=lambda done, total: progress.append((done, total)))
    rows = json.loads((tmp_path / "out/report.json").read_text(encoding="utf8"))["per_image"]
    assert len(rows) == len({row["file"] for row in rows}) == 5
    assert summary["exported_predictions"] == summary["evaluated_images"] == 4
    assert summary["failed_images"] == 1
    assert progress == [(i, 5) for i in range(1, 6)]


def test_convert_keeps_gt_ids(tmp_path, monkeypatch):
    gt = tmp_path / "gt"
    gt.mkdir()
    objects = [dict(geometryType="rectangle", classTitle=name, points={"exterior": [[1, 2], [10, 12]]})
               for name in ["helmet", "person"]]
    (gt / "0.jpg.json").write_text(json.dumps({"objects": objects}))
    pipe = fake_pipeline(tmp_path, monkeypatch, gt_path=gt, ann_format="datasetninja", classes=["person"])
    assert pipe.output_names == {0: "helmet", 1: "person"}
    pipe._process_one(pipe.image_paths[0])
    assert (pipe.prelabel_dir / "0.txt").read_text().startswith("1 ")


@pytest.mark.parametrize("count", [1, 2, 19, 20, 21])
def test_p95(count):
    samples = [{"predict_ms": i, "inference": 100} for i in range(1, count + 1)]
    stats = latency_stats(samples, 3, .001)
    assert stats["p95_ms"] == (count if count < 20 else count - 1)
    assert stats["mean_ms"] == (count + 1) / 2


def test_threshold_boundaries(tmp_path):
    for value in (.249, .25):
        JobCreateRequest(models=["x.pt"], eval_conf=value, conf_threshold=.25)
    with pytest.raises(ValueError):
        JobCreateRequest(models=["x.pt"], eval_conf=.251)
    with pytest.raises(ValueError):
        SeriesCreateRequest(name="test", images_upload_id="a", gt_upload_id="b", eval_conf=.251)
    with pytest.raises(ValueError):
        PipelineConfig("x.pt", tmp_path, tmp_path, eval_conf=.251)


def test_gpu_fallback_not_sticky(monkeypatch):
    cache = runners.RunnerCache()
    devices = iter(["cpu", "cuda"])
    monkeypatch.setattr(runners, "load_runner", lambda *_: SimpleNamespace(device=next(devices)))
    assert cache.get("onnx", "m.onnx", "cuda")[0].device == "cpu"
    assert cache.get("onnx", "m.onnx", "cuda")[0].device == "cuda"
    assert cache.get("onnx", "m.onnx", "cuda")[1]


def test_warm_metadata_and_refresh(tmp_path, monkeypatch):
    path = tmp_path / "warm.pt"
    path.write_bytes(b"one")
    cache = runners.RunnerCache()
    calls = []
    def load(*args):
        calls.append(args)
        return SimpleNamespace(names={0: "car"}, device="cpu")
    monkeypatch.setattr(runners, "load_runner", load)
    for _ in range(2):
        assert runner_names("ultralytics", str(path), cache) == {0: "car"}
    cache.get("ultralytics", str(path), "cpu")
    assert len(calls) == 1
    path.write_bytes(b"second")
    cache.get("ultralytics", str(path), "cpu")
    assert len(calls) == 2


def test_registry_and_unicode_mapping(tmp_path, monkeypatch):
    assert all(r[k].strip() for r in list_runners() for k in ("hint", "benefit", "limitation"))
    assert set(runners.RUNNERS) == {"ultralytics", "onnx", "torchvision", "custom", "external", "predictions"}
    assert [r["id"] for r in list_runners()] == list(runners.RUNNERS)
    monkeypatch.setattr("backend_api.routers.models.model_classes", lambda *_: {3: "STRASSE"})
    svc = SimpleNamespace(uploads=SimpleNamespace(require_kind=lambda *_: {"classes": ["Straße", "bus"]}))
    result = suggest_mapping("m.pt", "g", "custom", [], svc)
    assert result["rows"] == [{"name": "Straße", "id": 3}, {"name": "bus", "id": None}]


def test_mapping_ambiguous_and_duplicate_gt(monkeypatch):
    from gt_loader import resolve_gt_mapping
    names = {2: "BUS", 5: "bus"}
    labels = ["bus"]
    svc = SimpleNamespace(uploads=SimpleNamespace(require_kind=lambda *_: {"classes": labels}))
    monkeypatch.setattr("backend_api.routers.models.model_classes", lambda *_: names)
    assert suggest_mapping("m.pt", "g", "custom", [], svc)["rows"][0]["id"] is None
    with pytest.raises(ValueError, match="Ambiguous"):
        resolve_gt_mapping(labels, names, [], {})
    assert resolve_gt_mapping(labels, names, [], {"bus": 5}) == {0: 5}
    labels.append(" BUS ")
    with pytest.raises(ApiError):
        suggest_mapping("m.pt", "g", "custom", [], svc)


def test_comparison_preserves_decimal_metric_differences():
    service = CompareService(None, None)
    jobs = [{"job_id": "a", "mAP": .132}, {"job_id": "b", "mAP": .1321},
            {"job_id": "c", "mAP": .132}]
    first = service._delta(jobs, "first")
    assert first["b"]["mAP"] == .0001
    assert first["b"]["fps"] is None
    assert first["c"]["mAP"] == 0
    assert service._delta(jobs, "previous")["c"]["mAP"] == -.0001


def test_mapping_and_round_status():
    def job(sha, mid):
        return dict(config=dict(gt_upload_id="gt", class_map={"person": mid}),
                    model_meta={"sha256": sha}, model="same.pt")
    assert not mapping_warnings([job("one", 0), job("two", 1)])
    assert mapping_warnings([job("one", 0), job("one", 1)])[0]["code"] == "class_map_mismatch"
    svc = object.__new__(SeriesService)
    svc._job_status = lambda key: key
    for pair in (["failed", "done"], ["done", "failed"]):
        assert svc.round_status({"job_ids": pair}) == "failed"


@pytest.mark.parametrize("failure", ["dataset", "model", "second_job", "series"])
def test_group_not_published(tmp_path, monkeypatch, failure):
    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    settings = Settings()
    iid, gid = "a"*12, "b"*12
    metadata = {iid: dict(upload_id=iid, revision=1), gid: dict(upload_id=gid, revision=1,
                linked_upload_id=iid, classes=["car"])}
    def require(uid, _kind):
        return metadata[uid]
    for file in ["a.pt", "b.pt"]:
        (tmp_path / file).write_bytes(b"one")
    jobs = job_service.JobService(settings, require, lambda name: str(tmp_path / name))
    series = SeriesService(settings, require, jobs)
    jobs.bind_series(series)
    sid = series.create(dict(images_upload_id=iid, gt_upload_id=gid))["id"]
    def load(*args):
        if failure == "dataset":
            metadata[gid]["revision"] += 1
        if failure == "model":
            (tmp_path / "a.pt").write_bytes(b"changed")
        return {0: "car"}
    monkeypatch.setattr(job_service.sandbox, "names", load)
    original = job_service.write_json
    def write(path, data):
        if failure == "second_job" and data.get("model") == "b.pt":
            raise OSError("disk full")
        original(path, data)
    monkeypatch.setattr(job_service, "write_json", write)
    if failure == "series":
        def fail(_):
            raise OSError("disk full")
        monkeypatch.setattr(series, "_write", fail)
    with pytest.raises(ApiError if failure in ("dataset", "model") else OSError):
        jobs.create(JobCreateRequest(models=["a.pt","b.pt"], series_id=sid))
    assert not jobs._jobs and jobs._queue.empty() and not list(jobs.jobs_root.iterdir())
    assert series.get(sid)["last_round"] == 0
