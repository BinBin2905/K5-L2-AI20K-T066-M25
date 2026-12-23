"""Loopback test service, either in-process or in a pinned local image."""
import base64
import io
import json
import os
import re
import subprocess
import secrets
import socket
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from PIL import Image

from examples.custom_model_api.server import model_api


class Runtime:
    yolo = False

    def __init__(self, **options):
        self.token = secrets.token_urlsafe(32)
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(model_api(self.token, classes={"0": "person"}, **options), log_level="error",
                                    access_log=False, lifespan="off", timeout_graceful_shutdown=1))
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [self.sock]}, daemon=True)

    def start(self, timeout=5, test=False):
        self.thread.start()
        deadline = time.monotonic() + timeout
        while not self.server.started:
            if not self.thread.is_alive() or time.monotonic() >= deadline:
                raise TimeoutError("Fixture startup timeout")
            time.sleep(.01)
        return probe(self, timeout, test)

    def close(self):
        self.server.should_exit = True
        if self.thread.ident is not None:
            self.thread.join(3)
        self.sock.close()
        if self.thread.is_alive():
            raise RuntimeError("Cannot stop fixture")


def probe(runtime, timeout, test):
    with httpx.Client(base_url=f"http://127.0.0.1:{runtime.port}", trust_env=False, timeout=timeout,
                      headers={"Authorization": f"Bearer {runtime.token}"}) as client:
        deadline = time.monotonic() + timeout
        while True:
            try:
                health = client.get("/health").raise_for_status().json()
                break
            except httpx.TransportError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.1)
        if health.get("status") != "ok":
            raise ValueError("Fixture unhealthy")
        classes = client.get("/classes").raise_for_status().json()["classes"]
        if classes != {"0": "person"}:
            raise ValueError("Unexpected fixture classes")
        if test:
            def predict(image):
                data = io.BytesIO()
                image.save(data, "PNG")
                response = client.post("/predict", files={"image": ("sample.png", data.getvalue())},
                                       data={"conf": ".25" if runtime.yolo else ".1", "iou": ".7"})
                return response.raise_for_status().json()["predictions"]

            if predict(Image.new("RGB", (100, 100), "black")) != []:
                raise ValueError("Unexpected detection on blank image")
            if runtime.yolo:
                with Image.open(Path(__file__).resolve().parents[1] / "landing/31.jpg") as photo:
                    validate_people(predict(photo), *photo.size)
            elif predict(Image.new("RGB", (100, 100), "white")) != [
                {"bbox": [10,20,90,80], "confidence": .99, "class_id": 0}
            ]:
                raise ValueError("Fixture predictions mismatch")
        return classes


def validate_people(rows, width, height):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a person on the street photo")
    for row in rows:
        x1, y1, x2, y2 = row["bbox"]
        if not (row["class_id"] == 0 and .25 <= row["confidence"] <= 1
                and 0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            raise ValueError("Invalid person prediction")


def docker(*args, timeout=10):
    return subprocess.run(["docker", *args], check=True, timeout=timeout,
                          capture_output=True, text=True).stdout.strip()


def resource_flags():
    cpus = float(os.getenv("M25_RUNTIME_CPUS", "1"))
    memory = int(os.getenv("M25_RUNTIME_MEMORY_MB", "256"))
    if not (0.25 <= cpus <= 2 and 128 <= memory <= 3072):
        raise ValueError("Expected 0.25–2 CPUs and 128–3072 MiB")
    flags = [f"--cpus={cpus:g}", f"--memory={memory}m", f"--memory-swap={memory}m"]
    gpu = os.getenv("M25_RUNTIME_GPU", "")
    if gpu:
        if not re.fullmatch(r"[0-9]+", gpu):
            raise ValueError("Expected a single GPU index")
        flags.extend(["--gpus", f"device={gpu}"])
    return flags


class DockerRuntime(Runtime):
    """Operator-pinned fixture. No network, user mounts or uploaded code."""
    def __init__(self, digest, uid, *, yolo=False):
        self.yolo = yolo
        if not re.fullmatch("[a-f0-9]{64}", digest) or not re.fullmatch("[a-f0-9]{16,24}", uid):
            raise ValueError("Invalid pinned image or runtime ID")
        self.image = "sha256:" + digest
        self.name = "m25-fixture-" + uid
        self.lock = threading.Lock()
        self.process = None
        super().__init__(predict_image=self.predict)

    def start(self, test=False):
        scratch = ["--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777"] if self.yolo else []
        self.process = subprocess.Popen([
            "docker", "run", "-i", "--pull=never", "--rm", "--name", self.name,
            "--label", "m25.lease=" + self.name, "--network=none", "--read-only",
            "--user=65532:65532", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--pids-limit=64", *resource_flags(), *scratch,
            "--log-driver=none", self.image], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        # Require a round trip through this container before issuing a lease.
        return super().start(timeout=22 if self.yolo else 8, test=True)

    def predict(self, data, conf, iou):
        payload = json.dumps([base64.b64encode(data).decode(), conf, iou])
        with self.lock:
            proc = self.process
            proc.stdin.write(payload.encode() + b"\n")
            proc.stdin.flush()
            line = proc.stdout.readline(2 * 1024**2 + 1)
            if not line.endswith(b"\n"):
                raise RuntimeError("Incomplete fixture response")
            return json.loads(line)

    @staticmethod
    def remove(uid):
        if not re.fullmatch("[a-f0-9]{16,24}", uid):
            raise ValueError("Invalid lease ID")
        name = "m25-fixture-" + uid
        cid = docker("ps", "-aq", "--no-trunc", "--filter", "name=^/" + name + "$",
                     "--filter", "label=m25.lease=" + name)
        if cid:
            docker("rm", "-f", cid)

    def close(self):
        try:
            if self.process:
                self.remove(self.name.removeprefix("m25-fixture-"))
                self.process.wait(timeout=4)
                self.process.stdin.close()
                self.process.stdout.close()
        finally:
            super().close()
