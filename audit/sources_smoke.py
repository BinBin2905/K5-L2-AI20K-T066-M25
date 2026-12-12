"""Run from repo root. Starts temporary loopback-only services with synthetic data."""
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
from PIL import Image

from sandbox_smoke import archive


class Model(BaseHTTPRequestHandler):
    def reply(self, data):
        assert self.headers.get("Authorization") == "Bearer test-only"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        if self.path == "/health":
            return self.reply({"status": "ok"})
        assert self.path == "/classes"
        self.reply({"classes": {"0": "person"}})

    def do_POST(self):
        assert self.path == "/predict"
        data = self.rfile.read(int(self.headers["Content-Length"]))
        assert b"image.png" in data and b"\x89PNG" in data and b"sample.png" not in data
        self.server.calls += 1
        self.reply({"predictions": [{"bbox": [10,20,90,80], "confidence": .99, "class_id": 0}]})


def start(stack, env, *args):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    proc = subprocess.Popen([sys.executable, "-X", "utf8", *args, "--port", port], env=env)
    stack.callback(proc.wait, 10)
    stack.callback(proc.terminate)
    url = "http://127.0.0.1:" + port
    with httpx.Client(base_url=url, trust_env=False) as probe:
        for _ in range(240):
            assert proc.poll() is None, args
            try:
                if probe.get("/health").is_success:
                    return url
            except (httpx.ConnectError, httpx.ConnectTimeout):
                pass
            time.sleep(.25)
    raise TimeoutError(args)


def check(client):
    def call(path, **kwargs):
        response = client.request("POST" if kwargs else "GET", path, **kwargs)
        assert response.is_success, (path, response.status_code, response.text[:500])
        return response.json()

    image = io.BytesIO()
    Image.new("RGB", (100,100), "white").save(image, "PNG")
    pair = call("/uploads/pair", files=[
        ("images", ("sample.png", image.getvalue())),
        ("gt", ("classes.txt", b"person\n")),
        ("gt", ("sample.txt", b"0 .5 .5 .8 .6\n"))])
    data = archive([("classes.txt", "person"), ("sample.txt", "0 .5 .5 .8 .6 .99")])
    assert client.post("/models", files={"file": ("existing.zip", b"bad")}).status_code == 422
    call("/models", files={"file": ("existing.zip", data)})
    models = call("/models")["models"]
    assert {m["type"] for m in models} == {"external", "predictions"}
    specs = [dict(model=m["name"], framework=m["type"], expected_sha256=m["sha256"]) for m in models]
    body = dict(images_upload_id=pair["images"]["upload_id"], gt_upload_id=pair["gt"]["upload_id"],
                device="cpu", models=specs)
    assert client.post("/jobs", json=body).json()["error"] == "external_consent"
    for spec in specs:
        if spec["framework"] == "external":
            spec["allow_external"] = True
    jobs = call("/jobs", json=body)["jobs"]
    assert len(jobs) == 2
    for job in jobs:
        path = "/jobs/" + job["job_id"]
        for _ in range(300):
            status = call(path)
            assert status["status"] != "failed", status["error"]
            if status["status"] == "done":
                break
            time.sleep(.2)
        result = call(path + "/result")
        s = result["summary"]
        assert s["mAP"] == 1 and s["latency"]["fps"] is None and s["latency_ms"] is None
        assert bool(result["per_image"][0].get("request_ms")) == (s["framework"] == "external")
        assert call(path + "/preview-compare", json={})["total"] == 1
        print("PASS", s["framework"], "mAP", s["mAP"], "FPS", s["latency"]["fps"])
    call("/compare?job_ids=" + ",".join(job["job_id"] for job in jobs))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root, ExitStack() as stack:
        server = stack.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), Model))
        server.calls = 0
        threading.Thread(target=server.serve_forever, daemon=True).start()
        stack.callback(server.shutdown)
        endpoint = f"http://127.0.0.1:{server.server_port}"
        models = Path(root)/"models"
        models.mkdir()
        (models/"approved.api").write_text(endpoint)
        env = dict(os.environ, WORKSPACE=root, M25_API_TOKENS=json.dumps({endpoint: "test-only"}))
        env["SANDBOX_URL"] = start(stack, env, "script/worker_api.py")
        api = start(stack, env, "-m", "uvicorn", "backend_api.main:app", "--host", "127.0.0.1")
        with httpx.Client(base_url=api, timeout=90, trust_env=False) as client:
            check(client)
        assert server.calls == 1
        print("PASS consent, API auth, preview and compare")
