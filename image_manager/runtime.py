"""One loopback fixture per lease. No container runtime or shell involved."""
import io
import secrets
import socket
import threading
import time

import httpx
import uvicorn
from PIL import Image

from examples.custom_model_api.server import model_api


class Runtime:
    def __init__(self):
        self.token = secrets.token_urlsafe(32)
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(model_api(self.token), log_level="error",
                                    access_log=False, lifespan="off", timeout_graceful_shutdown=1))
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [self.sock]}, daemon=True)

    def start(self, timeout=5, test=False):
        self.thread.start()
        deadline = time.monotonic() + timeout
        while not self.server.started:
            if not self.thread.is_alive() or time.monotonic() >= deadline:
                raise TimeoutError("Fixture startup timeout")
            time.sleep(.01)
        with httpx.Client(base_url=f"http://127.0.0.1:{self.port}", trust_env=False, timeout=timeout,
                          headers={"Authorization": f"Bearer {self.token}"}) as client:
            if client.get("/health").raise_for_status().json().get("status") != "ok":
                raise ValueError("Fixture unhealthy")
            classes = client.get("/classes").raise_for_status().json()["classes"]
            if classes != {"0": "person"}:
                raise ValueError("Unexpected fixture classes")
            if test:
                for color in ("black", "white"):
                    data = io.BytesIO()
                    Image.new("RGB", (100, 100), color).save(data, "PNG")
                    response = client.post("/predict", files={"image": ("sample.png", data.getvalue())},
                                           data={"conf": ".1", "iou": ".7"})
                    rows = response.raise_for_status().json()["predictions"]
                    expected = [] if color == "black" else [{"bbox": [10,20,90,80], "confidence": .99, "class_id": 0}]
                    if rows != expected:
                        raise ValueError("Fixture predictions mismatch")
            return classes

    def close(self):
        self.server.should_exit = True
        if self.thread.ident is not None:
            self.thread.join(3)
        self.sock.close()
        if self.thread.is_alive():
            raise RuntimeError("Cannot stop fixture")
