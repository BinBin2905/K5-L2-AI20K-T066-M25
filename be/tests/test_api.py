import io
import json
import sys
import threading
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

BE_DIR = Path(__file__).resolve().parent.parent
if str(BE_DIR) not in sys.path:
    sys.path.insert(0, str(BE_DIR))

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.core import ApiError, Settings
from api.main import create_app
from api.services import job_service as job_service_module


def _make_dummy_image_bytes(w: int = 320, h: int = 240) -> bytes:
    img = np.zeros((h, w, 3), dtype=np.uint8)
    cv2.rectangle(img, (40, 50), (160, 180), (200, 200, 200), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _make_supervisely_gt_bytes() -> bytes:
    data = {
        "objects": [
            {
                "classTitle": "car",
                "geometryType": "rectangle",
                "points": {"exterior": [[40, 50], [160, 180]]},
            }
        ]
    }
    return json.dumps(data).encode("utf-8")


def _make_zip_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("WORKSPACE", str(tmp_path / "workspace"))
    settings = Settings()
    app = create_app(settings)
    with TestClient(app) as tc:
        yield tc


def test_health_and_models(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "cuda_available" in body
    assert body["version"] == "1.0.0"

    r_models = client.get("/models")
    assert r_models.status_code == 200
    assert "models" in r_models.json()


def test_yolo26m_is_listed_and_resolved(client: TestClient):
    models_dir = client.app.state.settings.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)
    (models_dir / "yolo26m.pt").write_bytes(b"test weights")

    models = client.get("/models").json()["models"]
    yolo26m = next(item for item in models if item["name"] == "yolo26m.pt")
    assert yolo26m["type"] == "yolo"

    job_service = client.app.state.job_service
    resolved = Path(job_service._resolve_model("yolo26m"))
    assert resolved.name == "yolo26m.pt"
    assert resolved.parent == models_dir


def test_model_resolver_rejects_external_paths_and_name_substrings(client: TestClient):
    job_service = client.app.state.job_service
    with pytest.raises(ApiError):
        job_service._resolve_model("custom-rtdetr-backdoor")
    with pytest.raises(ApiError):
        job_service._resolve_model(r"..\outside\rtdetr-l.pt")

    model_file = client.app.state.settings.models_dir / "best.pt"
    model_file.write_bytes(b"test weights")
    assert Path(job_service._resolve_model("best.pt")) == model_file.resolve()


def test_pipeline_loads_yolo_and_rtdetr_models(monkeypatch):
    from config import PipelineConfig
    from pipeline import PreLabelPipeline

    loaded = []

    class FakeYOLO:
        def __init__(self, model_path):
            loaded.append(model_path)

    class FakeRTDETR:
        def __init__(self, model_path):
            loaded.append(model_path)

    monkeypatch.setitem(
        sys.modules,
        "ultralytics",
        SimpleNamespace(YOLO=FakeYOLO, RTDETR=FakeRTDETR),
    )
    pipeline = PreLabelPipeline(PipelineConfig(
        model="yolo26m.pt",
        images_dir=".",
        output_dir=".",
    ))
    model = pipeline._load_model("cpu", __import__("logging").getLogger("test"))

    assert isinstance(model, FakeYOLO)
    assert loaded == ["yolo26m.pt"]

    rtdetr_pipeline = PreLabelPipeline(PipelineConfig(
        model="rtdetr-l.pt",
        images_dir=".",
        output_dir=".",
    ))
    rtdetr_model = rtdetr_pipeline._load_model("cpu", __import__("logging").getLogger("test"))
    assert isinstance(rtdetr_model, FakeRTDETR)
    assert loaded[-1] == "rtdetr-l.pt"


@pytest.mark.parametrize(
    ("ann_format", "class_map", "gt_extension", "gt_content", "expected_class"),
    [
        (
            "datasetninja",
            {"pedestrian": 0},
            ".jpg.json",
            json.dumps({
                "objects": [
                    {
                        "classTitle": "person",
                        "geometryType": "rectangle",
                        "points": {"exterior": [[40, 50], [160, 180]]},
                    },
                    {
                        "classTitle": "train",
                        "geometryType": "rectangle",
                        "points": {"exterior": [[40, 50], [160, 180]]},
                    },
                ],
            }).encode("utf-8"),
            "pedestrian",
        ),
        (
            "yolo",
            None,
            ".txt",
            b"0 0.3125 0.479167 0.375 0.541667\n",
            "person",
        ),
    ],
)
def test_yolo_job_runs_end_to_end_with_gt_mapping_and_nested_names(
    client: TestClient,
    monkeypatch,
    ann_format: str,
    class_map: dict[str, int] | None,
    gt_extension: str,
    gt_content: bytes,
    expected_class: str,
):
    class FakeBoxes:
        xyxy = np.array([[40.0, 50.0, 160.0, 180.0]])
        cls = np.array([0.0])
        conf = np.array([0.9])

        def __len__(self):
            return len(self.xyxy)

    class FakeResult:
        boxes = FakeBoxes()

        def plot(self):
            return np.zeros((240, 320, 3), dtype=np.uint8)

    class FakeYOLO:
        names = {0: "person"}
        predict_calls = 0

        def __init__(self, _model_path):
            pass

        def predict(self, **_kwargs):
            type(self).predict_calls += 1
            return [FakeResult()]

    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=FakeYOLO))
    model_path = client.app.state.settings.models_dir / "yolo26m.pt"
    model_path.write_bytes(b"test weights")

    image_zip = _make_zip_bytes({
        "a/frame.jpg": _make_dummy_image_bytes(),
        "b/frame.jpg": _make_dummy_image_bytes(),
    })
    gt_zip = _make_zip_bytes({
        f"a/frame{gt_extension}": gt_content,
        f"b/frame{gt_extension}": gt_content,
    })
    pair_response = client.post(
        "/uploads/pair",
        files=[
            ("images", ("images.zip", image_zip, "application/zip")),
            ("gt", ("gt.zip", gt_zip, "application/zip")),
        ],
    )
    assert pair_response.status_code == 200
    pair = pair_response.json()

    request_data = {
        "models": ["yolo26m.pt"],
        "images_upload_id": pair["images"]["upload_id"],
        "gt_upload_id": pair["gt"]["upload_id"],
        "ann_format": ann_format,
        "device": "cpu",
    }
    if class_map is not None:
        request_data["class_map"] = class_map
    job_response = client.post("/jobs", json=request_data)
    assert job_response.status_code == 202
    job_id = job_response.json()["jobs"][0]["job_id"]

    for _ in range(100):
        job_detail = client.get(f"/jobs/{job_id}").json()
        if job_detail["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(0.05)
    assert job_detail["status"] == "done", job_detail

    result = client.get(f"/jobs/{job_id}/result").json()
    summary = result["summary"]
    assert summary["mAP_50"] == 1.0
    assert summary["correction_rate"] == 0.0
    assert summary["gt_stats"]["total_gt_boxes"] == 2
    assert summary["gt_stats"]["classes"] == {expected_class: 2}
    assert {item["image"] for item in result["report"]["per_image"]} == {
        "a/frame.jpg",
        "b/frame.jpg",
    }
    assert FakeYOLO.predict_calls == 3 + 2

    prelabels = client.get(f"/jobs/{job_id}/images?kind=prelabel").json()
    assert {item["name"] for item in prelabels["items"]} == {
        "a/frame.txt",
        "b/frame.txt",
    }
    previews = client.get(f"/jobs/{job_id}/images?kind=preview").json()
    assert {item["name"] for item in previews["items"]} == {
        "a/frame.jpg",
        "b/frame.jpg",
    }


def test_invalid_id_returns_404(client: TestClient):
    r = client.get("/uploads/not-a-valid-id")
    assert r.status_code == 404
    assert r.json()["error"] == "not_found"

    r2 = client.get("/jobs/123")
    assert r2.status_code == 404
    assert r2.json()["error"] == "not_found"


def test_validation_error_format_422(client: TestClient):
    r = client.post("/jobs", json={"conf_threshold": 2.5})
    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "invalid_params"
    assert "models" in body["missing"]
    assert "images_upload_id" in body["missing"]
    assert any(item["field"] == "conf_threshold" for item in body["invalid"])


def test_uploads_zip_pair_list_replace_delete(client: TestClient):
    img_bytes = _make_dummy_image_bytes()
    gt_bytes = _make_supervisely_gt_bytes()

    img_zip = _make_zip_bytes({
        "val/img1.jpg": img_bytes,
        "__MACOSX/._img1.jpg": b"junk",
        "val/.hidden.jpg": img_bytes,
        "val/readme.txt": b"ignore",
    })
    gt_zip = _make_zip_bytes({
        "ann/img1.jpg.json": gt_bytes,
    })

    r_pair = client.post(
        "/uploads/pair",
        data={"name": "bdd_sample"},
        files=[
            ("images", ("images.zip", img_zip, "application/zip")),
            ("gt", ("gt.zip", gt_zip, "application/zip")),
        ],
    )
    assert r_pair.status_code == 200
    pair = r_pair.json()
    img_id = pair["images"]["upload_id"]
    gt_id = pair["gt"]["upload_id"]
    assert pair["images"]["num_files"] == 1
    assert pair["images"]["skipped"] == 3
    assert pair["images"]["linked_upload_id"] == gt_id
    assert pair["gt"]["linked_upload_id"] == img_id

    r_invalid_replace = client.put(
        f"/uploads/{img_id}",
        files=[("files", ("not-an-image.txt", b"invalid", "text/plain"))],
    )
    assert r_invalid_replace.status_code == 400
    assert r_invalid_replace.json()["error"] == "no_valid_files"

    # List unlinked should be empty
    r_unlinked = client.get("/uploads?unlinked=true")
    assert r_unlinked.status_code == 200
    assert r_unlinked.json() == []

    # Detail and files
    r_det = client.get(f"/uploads/{img_id}")
    assert r_det.status_code == 200
    assert r_det.json()["sample_files"] == ["val/img1.jpg"]

    r_files = client.get(f"/uploads/{img_id}/files")
    assert r_files.status_code == 200
    assert r_files.json()["total"] == 1
    file_url = r_files.json()["items"][0]["url"]

    r_dl = client.get(file_url)
    assert r_dl.status_code == 200
    assert r_dl.content == img_bytes

    # Replace images
    r_put = client.put(
        f"/uploads/{img_id}",
        files=[("files", ("img2.jpg", img_bytes, "image/jpeg"))],
    )
    assert r_put.status_code == 200
    assert r_put.json()["num_files"] == 1
    assert r_put.json()["sample_files"] == ["img2.jpg"]

    # Delete with cascade=false unlinks the other
    r_del = client.delete(f"/uploads/{img_id}?cascade=false")
    assert r_del.status_code == 200
    r_gt_after = client.get(f"/uploads/{gt_id}")
    assert r_gt_after.status_code == 200
    assert r_gt_after.json()["linked_upload_id"] is None


def test_upload_endpoint_accepts_more_than_1000_files(client: TestClient):
    files = [
        ("files", (f"image_{idx}.jpg", b"x", "image/jpeg"))
        for idx in range(1001)
    ]

    response = client.post(
        "/uploads",
        data={"kind": "images"},
        files=files,
    )

    assert response.status_code == 200, response.json()
    assert response.json()["num_files"] == 1001


def test_job_progress_updates_live_counters(client: TestClient, monkeypatch):
    pipeline_started = threading.Event()
    continue_pipeline = threading.Event()

    class BlockingPipeline:
        def __init__(self, _config):
            self.warnings = []
            self.counters = {"processed": 0, "failed": 0, "missing_gt": 0}

        def run(self, progress_cb=None, cancel_event=None):
            self.counters.update(processed=1, missing_gt=1)
            progress_cb(1, 2)
            pipeline_started.set()
            continue_pipeline.wait(timeout=5)

    monkeypatch.setattr(job_service_module, "PreLabelPipeline", BlockingPipeline)
    upload_response = client.post(
        "/uploads",
        data={"kind": "images"},
        files=[("files", ("image.jpg", _make_dummy_image_bytes(), "image/jpeg"))],
    )
    assert upload_response.status_code == 200

    job_response = client.post("/jobs", json={
        "models": ["yolo26m"],
        "images_upload_id": upload_response.json()["upload_id"],
        "device": "cpu",
    })
    assert job_response.status_code == 202
    job_id = job_response.json()["jobs"][0]["job_id"]

    try:
        assert pipeline_started.wait(timeout=3)
        job_detail = client.get(f"/jobs/{job_id}").json()
        assert job_detail["status"] == "running"
        assert job_detail["progress"]["done"] == 1
        assert job_detail["counters"] == {
            "processed": 1,
            "failed": 0,
            "missing_gt": 1,
        }
    finally:
        continue_pipeline.set()

    for _ in range(40):
        job_detail = client.get(f"/jobs/{job_id}").json()
        if job_detail["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(0.05)
    assert job_detail["status"] == "done"


def test_rtdetr_job_end_to_end_and_preview_compare(client: TestClient):
    if not Path("rtdetr-l.pt").exists():
        pytest.skip("rtdetr-l.pt not present in repo root")

    img_bytes = _make_dummy_image_bytes()
    gt_bytes = _make_supervisely_gt_bytes()

    r_pair = client.post(
        "/uploads/pair",
        files=[
            ("images", ("img1.jpg", img_bytes, "image/jpeg")),
            ("gt", ("img1.jpg.json", gt_bytes, "application/json")),
        ],
    )
    assert r_pair.status_code == 200
    img_id = r_pair.json()["images"]["upload_id"]
    gt_id = r_pair.json()["gt"]["upload_id"]

    # Run 2 jobs with same config so we can test /compare as well
    r_job = client.post(
        "/jobs",
        json={
            "models": ["rtdetr-l.pt", "rtdetr-l.pt"],
            "images_upload_id": img_id,
            "gt_upload_id": gt_id,
            "ann_format": "datasetninja",
            "conf_threshold": 0.25,
            "device": "cpu",
        },
    )
    assert r_job.status_code == 202
    jobs = r_job.json()["jobs"]
    assert len(jobs) == 2
    job1_id = jobs[0]["job_id"]
    job2_id = jobs[1]["job_id"]

    # Poll until both done
    for jid in (job1_id, job2_id):
        for _ in range(120):
            rj = client.get(f"/jobs/{jid}")
            assert rj.status_code == 200
            st = rj.json()["status"]
            if st in ("done", "failed", "cancelled"):
                break
            time.sleep(0.5)
        assert rj.json()["status"] == "done", rj.json()

    # Check result, logs, images
    r_res = client.get(f"/jobs/{job1_id}/result")
    assert r_res.status_code == 200
    res_json = r_res.json()
    assert "summary" in res_json
    assert "mAP_50" in res_json["summary"]
    assert "report" in res_json
    assert len(res_json["report"]["per_image"]) == 1

    r_logs = client.get(f"/jobs/{job1_id}/logs?tail=50")
    assert r_logs.status_code == 200
    assert len(r_logs.json()["lines"]) > 0

    r_prev = client.get(f"/jobs/{job1_id}/images?kind=preview")
    assert r_prev.status_code == 200
    assert r_prev.json()["total"] == 1

    r_pre = client.get(f"/jobs/{job1_id}/images?kind=prelabel")
    assert r_pre.status_code == 200
    assert r_pre.json()["total"] == 1

    # Preview compare
    r_pc = client.post(
        f"/jobs/{job1_id}/preview-compare",
        json={"class_names": {"2": "car"}},
    )
    assert r_pc.status_code == 200
    assert r_pc.json()["total"] == 1
    comp_url = r_pc.json()["items"][0]["url"]
    assert client.get(comp_url).status_code == 200

    # Compare both jobs
    r_cmp = client.get(f"/compare?job_ids={job1_id},{job2_id}")
    assert r_cmp.status_code == 200
    cmp_body = r_cmp.json()
    assert len(cmp_body["jobs"]) == 2
    assert job2_id in cmp_body["delta"]
