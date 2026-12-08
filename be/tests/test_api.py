import io
import json
import sys
import time
import zipfile
from pathlib import Path

BE_DIR = Path(__file__).resolve().parent.parent
if str(BE_DIR) not in sys.path:
    sys.path.insert(0, str(BE_DIR))

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.core import Settings
from api.main import create_app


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
