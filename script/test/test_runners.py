import os
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from runners import RunnerCache, RunnerError, detect, load_runner


class Fixture(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.register_buffer("row", torch.tensor([[1., 2., 9., 8., 0., 0.]]))
        self.register_buffer("mask", torch.tensor([[0., 0., 0., 0., 1., 0.]]))

    def forward(self, x):
        return self.row + x[0, 0, 0, 0] * self.mask


@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.skipif(
    not os.getenv("CHECK_CUDA"), reason="requires CUDA"))])
def test_reuse(tmp_path, device):
    path = tmp_path / "fixture.pt"
    net = torch.jit.trace(Fixture(), torch.zeros(1, 3, 10, 10))
    net.save(str(path), _extra_files={"names.json": '["person"]'})
    cache = RunnerCache()
    try:
        first, hit = cache.get("custom", str(path), device)
        assert first.device == device
        assert not hit and first.names == {0: "person"}
        img = np.zeros((10, 10, 3), dtype=np.uint8)
        for value in (0, 255):
            runner, hit = cache.get("custom", str(path), device)
            assert hit and first is runner
            img[:, :, 2] = value
            out, _ = detect(runner, img, .5, .7)
            assert out["scores"].tolist() == ([1.] if value else [])
    finally:
        cache.clear()


def test_onnx_metadata_contract():
    from runners import ONNXRunner
    meta = {"names": "{0:'car'}", "task": "detect", "description": "YOLO26", "end2end": "False"}
    assert ONNXRunner.read_metadata(meta) == {0: "car"}
    with pytest.raises(ValueError, match="end2end"):
        ONNXRunner.read_metadata({**meta, "end2end": "True"})


def test_invalid():
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    for row in [[1, 1, 2, 2, .5, 3], [1, 1, 20, 2, .5, 0], [1, 1, 2, 2, float("nan"), 0]]:
        runner = SimpleNamespace(names={0: "car"}, predict=lambda *_: (torch.tensor([row]), None))
        with pytest.raises(RunnerError):
            detect(runner, img, .25, .7)
    with pytest.raises(ValueError):
        load_runner("onnx", "fake.pt", "cpu")


def test_torchvision(tmp_path):
    from torchvision.models.detection import fasterrcnn_resnet50_fpn
    path = tmp_path / "rcnn.pt"
    net = fasterrcnn_resnet50_fpn(weights=None, weights_backbone=None, num_classes=2)
    torch.save({"names": ["car"], "state_dict": net.state_dict()}, path)
    runner = load_runner("torchvision", path, "cpu")
    out, _ = detect(runner, np.zeros((64, 64, 3), dtype=np.uint8), .99, .7)
    assert set(out["labels"].tolist()) <= {0}


def test_worker_gt_and_cache(tmp_path, monkeypatch):
    import cv2
    import io
    from fastapi import UploadFile
    from backend_api.core import Settings
    from backend_api.schemas.jobs import JobCreateRequest
    from backend_api.services.job_service import JobService
    from backend_api.services.model_service import ModelService
    from backend_api.services.upload_service import UploadService

    monkeypatch.setenv("WORKSPACE", str(tmp_path))
    settings = Settings()
    uploads = UploadService(settings)
    models = ModelService(settings)
    jobs = JobService(settings, uploads.require_kind, models.resolve)

    def file(name, data):
        return UploadFile(filename=name, file=io.BytesIO(data))

    img = np.full((10, 10, 3), 255, dtype=np.uint8)
    images = uploads.save("images", [file("a.png", cv2.imencode(".png", img)[1].tobytes())],
                          None, None, None, None)
    iid = images["upload_id"]
    gt = uploads.save("gt", [file("classes.txt", b"helmet\npedestrian"),
                             file("a.txt", b"1 0.5 0.5 0.8 0.6")], None, iid, None, None)
    net = torch.jit.trace(Fixture(), torch.zeros(1, 3, 10, 10))
    data = net.save_to_buffer(_extra_files={"names.json": '["person"]'})
    models.save(file("demo.pt", data))
    models.save(file("demo.onnx", b"invalid"))
    assert len(models.list_models()["models"]) == 2
    models.delete("demo.onnx")
    assert models.get_meta("demo.pt")["sha256"]
    req = JobCreateRequest(models=[dict(model="demo.pt", framework="custom",
                                        class_map={"pedestrian": 0})],
                           classes=["pedestrian"], device="cuda:99",
                           images_upload_id=iid, gt_upload_id=gt["upload_id"])
    from backend_api.core import ApiError
    invalid = req.model_copy(deep=True)
    invalid.models[0].class_map = {"pedestrian": 7}
    with pytest.raises(ApiError):
        jobs.create(invalid)
    assert not jobs._jobs
    stages = []
    write = jobs._write_job
    def record(job):
        stages.append(job["progress"].get("stage"))
        write(job)
    monkeypatch.setattr(jobs, "_write_job", record)
    for hit in (False, True):
        stages.clear()
        response, status = jobs.create(req)
        assert status == 202
        jid = response["jobs"][0]["job_id"]
        jobs._queue.join()
        assert jobs.get(jid)["status"] == "done", jobs.get(jid)
        assert stages.index("prepare") < stages.index("predict") < stages.index("report")
        result = jobs.result(jid)
        assert result["summary"]["cache_hit"] is hit
        assert result["summary"]["actual_device"] == "cpu"
        assert result["summary"]["mAP"] == 1
        assert result["class_resolution"]["model_to_gt"] == {"0": 1}


def test_onnx_provider_fallback(monkeypatch, tmp_path):
    import onnxruntime as ort
    from config import PipelineConfig
    from pipeline import PreLabelPipeline

    class Session:
        def __init__(self, path, providers):
            assert providers[0][0] == "CUDAExecutionProvider"
            assert providers[0][1]["device_id"] == 1

        def get_providers(self):
            return ["CPUExecutionProvider"]

        def disable_fallback(self):
            pass

        def get_inputs(self):
            return [SimpleNamespace(type="tensor(float)", shape=[1, 3, 640, 640])]

        def get_outputs(self):
            return [SimpleNamespace(shape=[1, 5, 8400])]

        def get_modelmeta(self):
            return SimpleNamespace(custom_metadata_map={
                "names": "{0:'car'}", "task": "detect", "description": "YOLO26",
                "end2end": "False"})

    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 2)
    monkeypatch.setattr(ort, "get_available_providers", lambda: ["CUDAExecutionProvider"])
    monkeypatch.setattr(ort, "InferenceSession", Session)
    pipe = PreLabelPipeline(PipelineConfig("test.onnx", tmp_path, tmp_path, framework="onnx", device="cuda:1"))
    pipe._load_model()
    assert pipe.device == "cpu" and pipe.fallback and pipe.requested_device == "cuda:1"
