"""Compare native CUDA, loopback API and pinned Registry YOLO on images/ and gt/."""
import argparse
import json
import os
import re
import secrets
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

import httpx

from dynamic_smoke import local_stack
from sandbox_smoke import archive
from sources_smoke import start
from stack_compare import run


def approve(api, pinned):
    item = api.post("/image-submissions/registry", json={
        "name": "YOLO26n", "version": "v1", "reference": "127.0.0.1:15000/m25/yolo26n:v1",
    }).raise_for_status().json()
    path = "/image-submissions/" + item["id"]
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        item = api.get(path).raise_for_status().json()
        if item["state"] in {"pending_review", "failed", "rejected"}:
            break
        time.sleep(.5)
    if item["state"] != "pending_review" or "sha256:" + str(item["digest"]) != pinned:
        raise RuntimeError((item["state"], item["report"]))
    api.post(path + "/approve", params={"digest": item["digest"]}).raise_for_status()
    return item["id"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image_id", help="Trusted local YOLO26n image ID from the build")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not re.fullmatch("sha256:[0-9a-f]{64}", args.image_id) or args.output.exists():
        parser.error("Provide a pinned SHA-256 image ID and a new output path")
    weights = Path(os.environ["M25_YOLO_WEIGHTS"]).resolve(strict=True)
    images = sorted(Path("images").glob("*.jpg"))
    if not images:
        parser.error("No images/*.jpg")
    labels = {p.name: (Path("gt") / (p.name + ".json")).read_bytes() for p in images}
    gt = {name: sum(obj["geometryType"] == "rectangle" and obj["classTitle"] == "person"
                    for obj in json.loads(data)["objects"]) for name, data in labels.items()}
    assert sum(gt.values()) > 0
    dataset = {"images": archive((p.name, p.read_bytes()) for p in images),
               "gt": archive((name + ".json", data) for name, data in labels.items())}
    os.environ.update(PYTHON_DOTENV_DISABLED="1", M25_DEMO_MODE="1", M25_TRUSTED_IMAGE_IDS="",
                      M25_FIXTURE_IMAGE=args.image_id, M25_RUNTIME_MEMORY_MB="2048", M25_RUNTIME_CPUS="2",
                      M25_RUNTIME_GPU="", FRONTEND_URL="http://127.0.0.1:13000", CORS_EXTRA_ORIGINS="")
    with tempfile.TemporaryDirectory() as root, ExitStack() as stack:
        token = secrets.token_hex()
        endpoint = start(stack, dict(os.environ, M25_DEMO_TOKEN=token), "-m", "uvicorn",
                         "examples.custom_model_api.yolo:create_app", "--factory", "--host", "127.0.0.1",
                         headers={"Authorization": "Bearer " + token})
        # Warm the HTTP adapter on the same street photo used by the Docker probe.
        warmup = httpx.post(endpoint + "/predict", headers={"Authorization": "Bearer " + token},
                            files={"image": ("street.jpg", Path("landing/31.jpg").read_bytes())},
                            data={"conf": .25, "iou": .7}, timeout=60, trust_env=False)
        assert warmup.raise_for_status().json()["predictions"]
        os.environ.update(M25_APPROVED_APIS="yolo-person=" + endpoint, M25_API_TOKENS=json.dumps({endpoint: token}))
        client, env = local_stack(stack, root)
        uid = approve(client, args.image_id)
        client.post("/models/connect-api", json={"url": endpoint}).raise_for_status()
        client.post("/models", files={"file": ("yolo26n.pt", weights.read_bytes())}).raise_for_status()
        results = run(client, env["M25_SUBMIT_KEY"], uid, dataset=dataset)
        for name, result in results.items():
            summary = result["summary"]
            assert summary["evaluated_images"] == len(images) and summary["target_classes"] == ["person"]
            assert {row["file"]: row["num_gt"] for row in result["per_image"]} == gt
            print(name, summary["detection_counts"], summary["total_time_sec"])
        with args.output.open("x", encoding="utf8") as out:
            json.dump(results, out, ensure_ascii=False, indent=2)
