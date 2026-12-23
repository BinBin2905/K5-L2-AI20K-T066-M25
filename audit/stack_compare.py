"""Create a three-source practice group on the local stack with an already approved image."""
import argparse
import re
import time

import httpx
from dotenv import dotenv_values


def run(api, key, image_id, *, dataset=None):
    def call(path, **kwargs):
        response = api.request("POST" if kwargs else "GET", path, **kwargs)
        response.raise_for_status()
        return response.json()

    assert call("/health")["cuda_available"]
    assert call("/image-submissions/availability")["mode"] == "docker"
    catalog = {m["name"]: m for m in call("/models")["models"]}
    names = ["yolo26n.pt", "yolo-person.api", f"managed-{image_id}.api"]
    specs = [dict(model=name, expected_sha256=catalog[name]["sha256"],
                  framework="external" if i else "ultralytics", allow_external=bool(i))
             for i, name in enumerate(names)]
    from dynamic_smoke import practice_pair
    files = [(kind, (f"person-{kind}.zip", data)) for kind, data in (dataset or practice_pair()).items()]
    pair = call("/uploads/pair", files=files)
    body = dict(models=specs, device="cuda", classes=["person"],
                images_upload_id=pair["images"]["upload_id"], gt_upload_id=pair["gt"]["upload_id"])
    group = call("/jobs", headers={"X-Image-Key": key}, json=body)
    print("group", group["group_id"], flush=True)
    results = {}
    for job in group["jobs"]:
        path = "/jobs/" + job["job_id"]
        for _ in range(240):
            status = call(path)
            if status["status"] not in ("running", "queued"):
                break
            time.sleep(.5)
        assert status["status"] == "done", (job["model"], status.get("error"))
        results[job["model"]] = call(path + "/result")
        result = results[job["model"]]["summary"]
        assert result["processed_images"] == pair["images"]["num_files"] and not result["failed_images"]
        assert not result["missing_gt_images"]
        print(job["model"], result["actual_device"], "mAP", result["mAP"])
        if job["model"] == names[0]:
            assert result["actual_device"].startswith("cuda")
        else:
            assert result["request_latency"]["fps"] > 0
        if job["model"] == names[2]:
            assert status["model_meta"]["runtime_state"] == "released"
            assert result["actual_device"] == "docker"
            if dataset is None:
                assert result["mAP"] == 1
    comparison = call("/compare?group_id=" + group["group_id"])
    assert len(comparison["jobs"]) == 3 and len(comparison["delta"]) == 2
    print("PASS compare")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image_id")
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{16}", args.image_id):
        parser.error("Expected a 16-character approved submission ID")
    env = dotenv_values(".env", encoding="utf-8-sig")
    port = int(env.get("M25_WEB_PORT") or 3000)
    with httpx.Client(base_url=f"http://127.0.0.1:{port}/api", trust_env=False, timeout=90) as api:
        run(api, env["M25_SUBMIT_KEY"], args.image_id)
