"""Exercise a temporary manager, worker and backend on localhost with synthetic data."""
import io
import os
import secrets
import tempfile
import json
import hashlib
import tarfile
import time
from contextlib import ExitStack
from pathlib import Path

import httpx
import torch
from PIL import Image

from sandbox_smoke import Detector, archive
from sources_smoke import start


def practice_pair():
    images = []
    labels = [("classes.txt", "person")]
    for name, color in (("sample", "white"), ("two", "orange")):
        png = io.BytesIO()
        Image.new("RGB", (100, 100), color).save(png, "PNG")
        images.append((name + ".png", png.getvalue()))
        labels.append((name + ".txt", "0 .5 .5 .8 .6"))
    return {"images": archive(images), "gt": archive(labels)}


def local_stack(stack, root):
    with tarfile.open(Path(root) / "inspection.tar", "w") as tar:
        for name, content in (
            ("manifest.json", b'[{"Config":"config.json","Layers":["layer.tar"]}]'),
            ("config.json", b'{"os":"linux","architecture":"amd64"}'),
            ("layer.tar", b"placeholder"),
        ):
            item = tarfile.TarInfo(name)
            item.size = len(content)
            tar.addfile(item, io.BytesIO(content))
    env = dict(os.environ, WORKSPACE=str(Path(root)/"data"), M25_IMAGE_STORE=str(Path(root)/"store"),
               M25_IMAGE_SIMULATION="1", M25_TRUSTED_SHA256="", M25_MANAGER_KEY=secrets.token_hex(),
               M25_SUBMIT_KEY=secrets.token_hex(), M25_REVIEW_KEY=secrets.token_hex())
    base = start(stack, env, "-m", "uvicorn", "image_manager.main:app", "--host", "127.0.0.1")
    env["M25_MANAGER_PORT"] = base.split(":")[-1]
    env["SANDBOX_URL"] = start(stack, env, "script/worker_api.py")
    api = start(stack, env, "-m", "uvicorn", "backend_api.main:app", "--host", "127.0.0.1")
    client = stack.enter_context(httpx.Client(base_url=api, timeout=60, trust_env=False))
    return client, env


def run(client, env):
    submit = {"X-Image-Key": env["M25_SUBMIT_KEY"]}
    review = {"X-Image-Key": env["M25_REVIEW_KEY"]}
    route = "/image-submissions"
    mode = "docker" if env.get("M25_FIXTURE_IMAGE") else "simulation"
    assert client.get(route + "/availability").json() == {"mode": mode}
    assert client.get(route).status_code == 403
    version = dict(name="Sample", version="1")
    upload = dict(params={**version,"name":"Archive"}, content=(Path(env["WORKSPACE"]).parent / "inspection.tar").read_bytes(),
                  headers={**submit,"Content-Type":"application/x-tar"})
    tar_id = client.post(route, **upload).raise_for_status().json()["id"]
    assert client.post(route, **upload).status_code == 409
    assert client.post(f"{route}/{tar_id}/approve", headers=review).status_code == 409
    assert client.post(route, params=version, content=b"bad", headers=submit).status_code == 415
    bad = client.post(route, params={**version, "name": "Bad"}, content=b"bad",
                      headers={**submit, "Content-Type": "application/x-tar"}).raise_for_status().json()
    item = client.post(route+"/fixtures", json=version, headers=submit).raise_for_status().json()
    path = f"{route}/{item['id']}"

    def wait_for_review():
        for _ in range(300):
            info = client.get(path, headers=review).raise_for_status().json()
            if info["state"] == "pending_review":
                return info
            time.sleep(.1)
        raise AssertionError(info)

    wait_for_review()
    report = client.get(f"{route}/{tar_id}/report", headers=review).json()
    assert report["state"] == "quarantined" and report["archive_sha256"] and report["digest"] is None
    assert report["archive_sha256"] == hashlib.sha256(upload["content"]).hexdigest()
    assert client.get(route+"/"+bad["id"], headers=submit).json()["state"] == "rejected"
    assert client.put(f"{route}/{tar_id}", json=version, headers=submit).status_code == 409
    assert client.put(path, json=version, headers=review).status_code == 403
    assert client.put(path, json={**version, "reference":"127.0.0.1:15000/m25/person:v1"}, headers=submit).status_code == 403
    registry = {**version, "reference": "ghcr.io/example/model:v1"}
    assert client.put(path, json=registry, headers=submit).status_code == 409
    if mode == "simulation":
        assert client.post(route+"/registry", json=registry, headers=submit).status_code == 409
    updated = client.put(path, json={"name":"Edited", "version":"2"}, headers=submit).raise_for_status().json()
    assert updated["id"] == item["id"] and updated["state"] == "quarantined"
    info = wait_for_review()
    assert info["name"] == "Edited" and info["history"].count("pending_review") == 2
    assert client.post(path+"/approve", headers=submit).status_code == 403
    assert client.post(path+"/approve", headers=review, params={"digest":"bad"}).status_code == 409
    client.post(path+"/approve", headers=review, params={"digest":info["digest"]}).raise_for_status()
    print("PASS validation, rejection, reviewer permissions, digest")
    model = client.get("/models").json()["models"][0]
    assert bool(info.get("docker")) == bool(env.get("M25_FIXTURE_IMAGE"))
    assert model["classes"] == {"0": "person"}
    assert not list(Path(env["M25_IMAGE_STORE"]).rglob("????????????????????????.json"))
    img = io.BytesIO()
    Image.new("RGB", (100,100), "white").save(img, "PNG")
    pair = client.post("/uploads/pair", files=[
        ("images", ("sample.png", img.getvalue())), ("gt", ("classes.txt", b"person")),
        ("gt", ("sample.txt", b"0 .5 .5 .8 .6"))]).raise_for_status().json()
    trained = torch.jit.trace(Detector(), torch.zeros(1, 3, 100, 100))
    weights = trained.save_to_buffer(_extra_files={"names.json": '["person"]'})
    client.post("/models", files={"file": ("baseline.pt", weights)}).raise_for_status()
    spec = dict(model=model["name"], framework="external", allow_external=True, expected_sha256=model["sha256"])
    body = dict(images_upload_id=pair["images"]["upload_id"], gt_upload_id=pair["gt"]["upload_id"], device="cpu",
                models=[dict(model="baseline.pt", framework="custom"), spec])
    assert client.post("/jobs", json=body).status_code == 403
    jobs = client.post("/jobs", json=body, headers=submit).raise_for_status().json()["jobs"]
    assert client.put(path, json=version, headers=submit).json()["error"] == "model_in_use"
    assert client.delete(path, headers=review).json()["error"] == "model_in_use"

    def wait(job, cancel=False):
        job_path = "/jobs/"+job["job_id"]
        sent = False
        for _ in range(300):
            data = client.get(job_path).raise_for_status().json()
            assert data["status"] != "failed", data.get("error")
            if data["status"] in ("done", "cancelled"):
                break
            if cancel and not sent and data["progress"].get("stage") == "predict":
                client.post(job_path+"/cancel").raise_for_status()
                sent = True
            time.sleep(.1)
        assert data["status"] == ("cancelled" if cancel else "done"), data
        if job["model"] == model["name"]:
            assert data["model_meta"]["runtime_state"] == "released"
        if not cancel:
            summary = client.get(job_path+"/result").json()["summary"]
            assert summary["mAP"] == 1
            if job["model"] == model["name"]:
                assert summary["actual_device"] == ("docker" if info.get("docker") else "simulation")
            assert client.post(job_path+"/preview-compare", json={}).json()["total"] == 1

    for job in jobs:
        wait(job)
    client.get("/compare", params={"job_ids":",".join(j["job_id"] for j in jobs)}).raise_for_status()
    print("PASS TorchScript vs", "Docker" if info.get("docker") else "simulation", "mAP=1, preview, compare, release")
    batch = archive((f"{i}.png", img.getvalue()) for i in range(100))
    dataset = client.post("/uploads", data={"kind":"images"}, files={"files":("batch.zip", batch)}).json()
    cancel = client.post("/jobs", json={"models":[spec], "images_upload_id": dataset["upload_id"]}, headers=submit)
    wait(cancel.raise_for_status().json()["jobs"][0], True)
    client.post(path+"/revoke", headers=review).raise_for_status()
    assert client.post("/jobs", json=body, headers=submit).status_code == 409
    assert client.delete(path, headers=submit).status_code == 403
    assert client.delete(path, headers=review).raise_for_status().json()["ok"]
    assert client.get(path, headers=submit).status_code == 404
    for f in Path(env["WORKSPACE"]).rglob("job.json"):
        content = f.read_text(encoding="utf8")
        assert "http://127.0.0.1" not in content and all(env[k] not in content for k in ("M25_SUBMIT_KEY","M25_REVIEW_KEY","M25_MANAGER_KEY"))
    leases = [json.loads(p.read_text()) for p in Path(env["M25_IMAGE_STORE"]).rglob("?"*24 + ".json")]
    assert len(leases) == 2 and all(r["state"] == "released" for r in leases)
    print("PASS cancel, revoke, no service secrets in jobs")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root, ExitStack() as stack:
        run(*local_stack(stack, root))
