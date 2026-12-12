"""Exercise a disposable local stack. Creates uploads, model, jobs and preview artifacts."""
import argparse
import io
import time
import uuid
import zipfile

import httpx
import torch
from PIL import Image


class Detector(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.register_buffer("row", torch.tensor([[10., 20., 90., 80., .99, 0.]]))

    def forward(self, x):
        return self.row + x[0, 0, 0, 0] * 0


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in entries:
            z.writestr(name, content)
    return data.getvalue()


def smoke(client):
    def call(path, **kwargs):
        response = client.request("POST" if kwargs else "GET", path, **kwargs)
        assert response.is_success, (path, response.status_code, response.text[:500])
        return response.json()

    def wait(job_id, states):
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            job = call("/jobs/" + job_id)
            if job["status"] in states:
                return job
            assert job["status"] not in ("done", "failed", "cancelled"), job.get("error") or job["status"]
            time.sleep(.1)
        raise TimeoutError(job_id)

    print("Health", call("/health"))
    assert {r["id"] for r in call("/runners")} == {"custom", "onnx", "ultralytics", "torchvision", "external", "predictions"}
    image = io.BytesIO()
    Image.new("RGB", (100, 100), "white").save(image, "PNG")
    pair = call("/uploads/pair", files=[
        ("images", ("sample.png", image.getvalue())),
        ("gt", ("classes.txt", b"person\n")),
        ("gt", ("sample.txt", b"0 0.5 0.5 0.8 0.6\n"))])
    model = torch.jit.trace(Detector(), torch.zeros(1, 3, 100, 100))
    name = "smoke-" + uuid.uuid4().hex[:8] + ".pt"
    saved = call("/models", files={"file": (name, model.save_to_buffer(_extra_files={"names.json": '["person"]'}))})
    gt = pair["gt"]["upload_id"]
    mapping = call(f"/models/{name}/mapping?framework=custom&gt_id={gt}", json=[])
    assert mapping["rows"] == [{"name": "person", "id": 0}], mapping
    body = dict(images_upload_id=pair["images"]["upload_id"], gt_upload_id=gt, device="cpu",
                models=[{"model": name, "framework": "custom", "expected_sha256": saved["sha256"]}])
    for hit in (False, True):
        jid = call("/jobs", json=body)["jobs"][0]["job_id"]
        wait(jid, {"done"})
        result = call(f"/jobs/{jid}/result")["summary"]
        assert result["cache_hit"] is hit and result["mAP"] == 1 and result["processed_images"] == 1, result
        print("Done", jid, "mAP", result["mAP"], "cache", hit)

    preview = call(f"/jobs/{jid}/preview-compare", json={})
    assert preview["total"] == 1 and client.get(preview["items"][0]["url"]).is_success, preview
    print("Preview", preview["items"][0]["name"])
    batch = archive((f"{i}.png", image.getvalue()) for i in range(250))
    images = call("/uploads", data={"kind": "images"}, files={"files": ("batch.zip", batch)})
    body.update(images_upload_id=images["upload_id"], gt_upload_id=None)
    jid = call("/jobs", json=body)["jobs"][0]["job_id"]
    running = wait(jid, {"running"})
    deadline = time.monotonic() + 30
    while running["progress"]["stage"] == "prepare" and time.monotonic() < deadline:
        time.sleep(.04)
        running = call("/jobs/" + jid)
    assert running["progress"]["stage"] == "predict", running["progress"]
    call(f"/jobs/{jid}/cancel", json={})
    stopped = wait(jid, {"cancelled"})
    assert stopped["counters"]["processed"] < 250, stopped
    print("Cancelled", jid, running["progress"]["stage"], stopped["counters"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True, help="API port on an isolated test workspace")
    args = parser.parse_args()
    with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", timeout=90, trust_env=False) as client:
        smoke(client)
